"""
Monitoring Service
Core orchestration service that manages the monitoring loop.
Coordinates all sub-services: Kubernetes, Prometheus, Loki, Gemini, Healing.
"""

import asyncio
import logging
from datetime import datetime
from typing import Any, Optional

from models.schemas import (
    MonitoringState, PodInfo, PodMetrics, PodStatus,
)
from services.alert_service import AlertService
from services.gemini_service import GeminiService
from services.healing_service import SelfHealingService
from services.kubernetes_service import KubernetesService
from services.loki_service import LokiService
from services.prometheus_service import PrometheusService
from utils.logger import setup_logger

logger = setup_logger("monitoring_service", logging.INFO)


class MonitoringService:
    """
    Core monitoring orchestrator.

    Runs a continuous monitoring loop that:
    1. Fetches fresh pod list every cycle (NO caching)
    2. Collects metrics + logs concurrently
    3. Runs AI analysis on error logs
    4. Triggers self-healing if needed
    5. Replaces in-memory state
    """

    def __init__(self, config: dict[str, Any]):
        self.config = config
        self.interval_seconds = config.get("monitoring", {}).get("interval_seconds", 30)

        # Sub-services
        self.k8s      = KubernetesService(config)
        self.prometheus = PrometheusService(config)
        self.loki     = LokiService(config)
        self.gemini   = GeminiService(config)
        self.healing  = SelfHealingService(config, self.k8s)
        self.alerter  = AlertService(config)

        # In-memory state (replaced every cycle)
        self._state = MonitoringState()
        self._pods: dict[str, PodInfo] = {}

        # Asyncio control
        self._monitoring_task: Optional[asyncio.Task] = None
        self._stop_event: Optional[asyncio.Event] = None

        logger.info(f"✅ MonitoringService initialized | interval={self.interval_seconds}s")

    # ── Public properties ──────────────────────────────────────────────

    @property
    def is_running(self) -> bool:
        return self._state.is_running

    @property
    def state(self) -> MonitoringState:
        return self._state

    def get_all_pods(self) -> list[PodInfo]:
        return list(self._pods.values())

    def get_pod(self, namespace: str, pod_name: str) -> Optional[PodInfo]:
        return self._pods.get(f"{namespace}/{pod_name}")

    # ── Start / Stop ───────────────────────────────────────────────────

    async def start(self) -> bool:
        if self._state.is_running:
            logger.warning("Monitoring is already running")
            return False

        logger.info("▶️ Starting monitoring loop...")
        # Create a fresh event each time we start
        self._stop_event = asyncio.Event()
        self._state.is_running = True
        self._state.started_at = datetime.utcnow()
        self._state.stopped_at = None
        self._state.cycle_count = 0

        self._monitoring_task = asyncio.create_task(self._monitoring_loop())
        logger.info("✅ Monitoring loop started")
        return True

    async def stop(self) -> bool:
        if not self._state.is_running:
            logger.warning("Monitoring is not running")
            return False

        logger.info("⏹️ Stopping monitoring loop...")
        self._state.is_running = False
        self._state.stopped_at = datetime.utcnow()

        if self._stop_event:
            self._stop_event.set()

        if self._monitoring_task and not self._monitoring_task.done():
            self._monitoring_task.cancel()
            try:
                await asyncio.wait_for(self._monitoring_task, timeout=5.0)
            except (asyncio.CancelledError, asyncio.TimeoutError):
                pass

        logger.info("✅ Monitoring loop stopped")
        return True

    # ── Monitoring loop ────────────────────────────────────────────────

    async def _monitoring_loop(self):
        logger.info(f"🔁 Monitoring loop started — interval: {self.interval_seconds}s")

        while not self._stop_event.is_set():
            cycle_start = datetime.utcnow()

            try:
                await self._run_monitoring_cycle()
            except asyncio.CancelledError:
                logger.info("Monitoring loop cancelled")
                break
            except Exception as e:
                logger.error(f"❌ Cycle error: {e}", exc_info=True)
                self._state.errors_encountered += 1

            if self._stop_event.is_set():
                break

            # Wait for next interval using short sleeps so Ctrl+C works on Windows
            elapsed = (datetime.utcnow() - cycle_start).total_seconds()
            wait_time = max(0.0, self.interval_seconds - elapsed)
            logger.debug(f"⏱️ Cycle took {elapsed:.1f}s — waiting {wait_time:.0f}s")

            waited = 0.0
            while waited < wait_time and not self._stop_event.is_set():
                await asyncio.sleep(min(1.0, wait_time - waited))
                waited += 1.0

        logger.info("🔁 Monitoring loop exited")

    # ── Single monitoring cycle ────────────────────────────────────────

    async def _run_monitoring_cycle(self):
        self._state.cycle_count += 1
        self._state.last_cycle_at = datetime.utcnow()

        logger.info(
            f"━━━ Cycle #{self._state.cycle_count} ━━━ "
            f"[{self._state.last_cycle_at.strftime('%H:%M:%S')}]"
        )

        # ── Step 1: Fresh pod list ─────────────────────────────────────
        raw_pods = await asyncio.to_thread(self.k8s.fetch_all_pods)
        logger.info(f"📋 Step 1: Fetched {len(raw_pods)} pods")

        # ── Step 2: Build PodInfo objects ─────────────────────────────
        current_pods: dict[str, PodInfo] = {}
        for raw in raw_pods:
            pod_key = f"{raw['namespace']}/{raw['name']}"
            existing = self._pods.get(pod_key)
            previous_actions = existing.actions_taken if existing else []

            pod = PodInfo(
                name=raw["name"],
                namespace=raw["namespace"],
                phase=raw.get("phase", "Unknown"),
                is_protected=raw.get("is_protected", False),
                node_name=raw.get("node_name"),
                containers=raw.get("containers", []),
                actions_taken=previous_actions,
                metrics=PodMetrics(restart_count=raw.get("restart_count", 0)),
            )
            current_pods[pod_key] = pod

        # ── Step 3: Metrics + Logs concurrently (non-protected only) ──
        non_protected = [p for p in current_pods.values() if not p.is_protected]
        logger.info(
            f"📊 Step 2/3: {len(non_protected)} non-protected "
            f"({len(current_pods) - len(non_protected)} protected)"
        )

        metrics_tasks = [
            asyncio.to_thread(self.prometheus.get_pod_metrics, p.name, p.namespace)
            for p in non_protected
        ]
        log_tasks = [
            asyncio.to_thread(self.loki.fetch_pod_logs, p.name, p.namespace)
            for p in non_protected
        ]

        metrics_results = await asyncio.gather(*metrics_tasks, return_exceptions=True)
        log_results     = await asyncio.gather(*log_tasks,     return_exceptions=True)

        pod_logs: dict[str, list[str]] = {}
        for i, pod in enumerate(non_protected):
            pod_key = f"{pod.namespace}/{pod.name}"

            if not isinstance(metrics_results[i], Exception):
                m = metrics_results[i]
                m.restart_count = pod.metrics.restart_count
                pod.metrics = m
            else:
                logger.debug(f"Metrics error {pod_key}: {metrics_results[i]}")

            if not isinstance(log_results[i], Exception):
                pod.error_logs = log_results[i]
                pod_logs[pod_key] = log_results[i]
            else:
                logger.debug(f"Log error {pod_key}: {log_results[i]}")

        # ── Step 4: AI Analysis (batch) ────────────────────────────────
        pods_with_errors = {k: v for k, v in pod_logs.items() if v}
        if pods_with_errors:
            logger.info(f"🤖 Step 4: Gemini analysis for {len(pods_with_errors)} pods...")
            try:
                ai_analyses = await asyncio.to_thread(
                    self.gemini.analyze_pods_batch, pods_with_errors
                )
                for pod_key, analysis in ai_analyses.items():
                    if pod_key in current_pods:
                        current_pods[pod_key].ai_analysis = analysis
                logger.info(f"✅ AI analysis done: {len(ai_analyses)} pods")
            except Exception as e:
                logger.error(f"AI analysis error: {e}")
        else:
            logger.info("Step 4: No error logs — skipping AI analysis")

        # ── Step 5: Status + Self-Healing ─────────────────────────────
        total_actions = 0
        for pod in current_pods.values():
            pod.status = self.healing.determine_pod_status(pod)
            pod.last_updated = datetime.utcnow()

            if not pod.is_protected:
                actions = self.healing.evaluate_and_heal(pod)
                if actions:
                    pod.actions_taken = (pod.actions_taken + actions)[-20:]
                    total_actions += len(actions)
                    for action in actions:
                        try:
                            await asyncio.to_thread(
                                self.alerter.send_healing_alert, pod, action
                            )
                        except Exception:
                            pass

        # ── Step 6: Replace state ──────────────────────────────────────
        self._pods = current_pods
        s = self._state
        s.total_pods     = len(current_pods)
        s.protected_pods = sum(1 for p in current_pods.values() if p.is_protected)
        s.healthy_pods   = sum(1 for p in current_pods.values() if p.status == PodStatus.HEALTHY)
        s.warning_pods   = sum(1 for p in current_pods.values() if p.status == PodStatus.WARNING)
        s.critical_pods  = sum(1 for p in current_pods.values() if p.status == PodStatus.CRITICAL)
        s.total_actions_taken += total_actions

        logger.info(
            f"✅ Cycle #{s.cycle_count} done | "
            f"Total:{s.total_pods} Healthy:{s.healthy_pods} "
            f"Warning:{s.warning_pods} Critical:{s.critical_pods} "
            f"Actions:{total_actions}"
        )