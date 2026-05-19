"""
Self-Healing Service
Evaluates pod metrics and triggers automated remediation actions.
Implements cooldown tracking to prevent duplicate actions.
"""

import logging
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Any

from models.schemas import ActionType, HealingAction, PodInfo, PodMetrics, PodStatus
from services.kubernetes_service import KubernetesService
from utils.logger import setup_logger

logger = setup_logger("healing_service", logging.INFO)


class SelfHealingService:
    """Automated self-healing for Kubernetes pods."""

    def __init__(self, config: dict[str, Any], k8s_service: KubernetesService):
        self.config = config
        self.k8s = k8s_service
        self.thresholds = config.get("thresholds", {})
        self.healing_config = config.get("self_healing", {})
        self.enabled = self.healing_config.get("enabled", True)
        self.cooldown_seconds = self.healing_config.get("cooldown_seconds", 300)
        self.max_restarts_per_hour = self.healing_config.get("max_restarts_per_hour", 3)
        
        # Track last action time per pod to enforce cooldown
        self._last_action_time: dict[str, datetime] = {}
        # Track restart counts per hour per pod
        self._restart_counts: dict[str, list[datetime]] = defaultdict(list)
        
        logger.info(
            f"🔧 Self-healing service initialized: enabled={self.enabled}, "
            f"cooldown={self.cooldown_seconds}s, max_restarts={self.max_restarts_per_hour}/hr"
        )

    def evaluate_and_heal(self, pod: PodInfo) -> list[HealingAction]:
        """
        Evaluate a pod's health and trigger healing actions if needed.
        
        SAFETY RULES:
        - Never act on protected pods
        - Enforce cooldown between actions
        - Enforce hourly restart limits
        """
        actions = []

        # CRITICAL SAFETY CHECK: Never act on protected pods
        if pod.is_protected:
            logger.debug(f"🛡️ Skipping protected pod: {pod.namespace}/{pod.name}")
            return actions

        if not self.enabled:
            logger.debug("Self-healing disabled - skipping evaluation")
            return actions

        pod_key = f"{pod.namespace}/{pod.name}"

        # Check metrics thresholds
        issues = self._detect_issues(pod)
        
        if not issues:
            return actions

        logger.warning(
            f"⚠️ Issues detected for {pod_key}: {', '.join(issues)}"
        )

        # Check cooldown
        if not self._can_act(pod_key):
            logger.info(f"⏳ Cooldown active for {pod_key} - skipping action")
            return actions

        # Determine and execute healing action
        action = self._execute_healing(pod, issues)
        if action:
            actions.append(action)
            self._record_action(pod_key, action)

        return actions

    def _detect_issues(self, pod: PodInfo) -> list[str]:
        """Detect threshold violations for a pod."""
        issues = []
        metrics = pod.metrics

        cpu_threshold = self.thresholds.get("cpu_percent", 80.0)
        if metrics.cpu_percent > cpu_threshold:
            issues.append(f"CPU {metrics.cpu_percent:.1f}% > {cpu_threshold}%")

        mem_threshold = self.thresholds.get("memory_percent", 85.0)
        if metrics.memory_percent > mem_threshold:
            issues.append(f"Memory {metrics.memory_percent:.1f}% > {mem_threshold}%")

        restart_threshold = self.thresholds.get("restart_count", 5)
        if metrics.restart_count > restart_threshold:
            issues.append(f"Restarts {metrics.restart_count} > {restart_threshold}")

        net_error_threshold = self.thresholds.get("network_errors", 100)
        if metrics.network_errors > net_error_threshold:
            issues.append(f"Network errors {metrics.network_errors:.0f} > {net_error_threshold}")

        # Check pod phase
        if pod.phase in ["CrashLoopBackOff", "Error", "OOMKilled"]:
            issues.append(f"Pod phase: {pod.phase}")

        return issues

    def _can_act(self, pod_key: str) -> bool:
        """Check if action can be taken (cooldown + rate limit)."""
        now = datetime.utcnow()

        # Check cooldown
        last_action = self._last_action_time.get(pod_key)
        if last_action:
            elapsed = (now - last_action).total_seconds()
            if elapsed < self.cooldown_seconds:
                remaining = self.cooldown_seconds - elapsed
                logger.debug(f"Cooldown: {pod_key} - {remaining:.0f}s remaining")
                return False

        # Check hourly restart limit
        one_hour_ago = now - timedelta(hours=1)
        recent_restarts = [
            t for t in self._restart_counts[pod_key]
            if t > one_hour_ago
        ]
        self._restart_counts[pod_key] = recent_restarts  # Prune old entries

        if len(recent_restarts) >= self.max_restarts_per_hour:
            logger.warning(
                f"⚠️ Rate limit reached for {pod_key}: "
                f"{len(recent_restarts)} restarts in last hour"
            )
            return False

        return True

    def _execute_healing(self, pod: PodInfo, issues: list[str]) -> HealingAction | None:
        """Execute the appropriate healing action."""
        pod_key = f"{pod.namespace}/{pod.name}"
        reason = f"Auto-heal triggered: {'; '.join(issues)}"

        # Determine action type based on issues
        should_restart = any([
            any("Restarts" in i for i in issues),
            any("phase" in i for i in issues),
            pod.metrics.cpu_percent > 95,
            pod.metrics.memory_percent > 95,
        ])

        if should_restart:
            logger.info(f"🔄 Triggering pod restart for {pod_key}: {reason}")
            success, message = self.k8s.restart_pod(pod.namespace, pod.name)
            
            action = HealingAction(
                action_type=ActionType.RESTART,
                reason=reason,
                success=success,
                error_message=None if success else message,
                triggered_by="auto-healing-threshold",
            )
            
            if success:
                logger.info(f"✅ Pod restart successful: {pod_key}")
            else:
                logger.error(f"❌ Pod restart failed: {pod_key} - {message}")
            
            return action

        else:
            # Just alert for moderate threshold violations
            logger.info(f"📢 Alert triggered for {pod_key}: {reason}")
            return HealingAction(
                action_type=ActionType.ALERT,
                reason=reason,
                success=True,
                triggered_by="auto-healing-monitor",
            )

    def _record_action(self, pod_key: str, action: HealingAction):
        """Record action for cooldown and rate limiting."""
        now = datetime.utcnow()
        self._last_action_time[pod_key] = now
        
        if action.action_type == ActionType.RESTART:
            self._restart_counts[pod_key].append(now)
            logger.debug(
                f"Recorded restart for {pod_key}: "
                f"{len(self._restart_counts[pod_key])} in last hour"
            )

    def determine_pod_status(self, pod: PodInfo) -> PodStatus:
        """Determine overall pod health status based on metrics."""
        if pod.is_protected:
            return PodStatus.PROTECTED

        metrics = pod.metrics
        thresholds = self.thresholds
        cpu_t = thresholds.get("cpu_percent", 80.0)
        mem_t = thresholds.get("memory_percent", 85.0)
        restart_t = thresholds.get("restart_count", 5)

        # Critical conditions
        if (
            metrics.cpu_percent > cpu_t + 10
            or metrics.memory_percent > mem_t + 10
            or metrics.restart_count > restart_t
            or pod.phase in ["CrashLoopBackOff", "Error", "OOMKilled", "Failed"]
        ):
            return PodStatus.CRITICAL

        # Warning conditions
        if (
            metrics.cpu_percent > cpu_t
            or metrics.memory_percent > mem_t
            or metrics.restart_count > restart_t - 2
            or pod.phase in ["Pending", "Unknown"]
        ):
            return PodStatus.WARNING

        # Healthy
        if pod.phase == "Running":
            return PodStatus.HEALTHY

        return PodStatus.UNKNOWN