"""
Loki Log Service
Fetches and filters pod logs from Grafana Loki.
Falls back to mock logs immediately if Loki is unreachable.
"""

import logging
import threading
from datetime import datetime, timedelta
from typing import Any, Optional

from utils.logger import setup_logger

logger = setup_logger("loki_service", logging.INFO)

ERROR_KEYWORDS = [
    "error", "exception", "failed", "crash", "fatal", "critical",
    "panic", "oom", "killed", "timeout", "connection refused",
    "segfault", "stacktrace", "traceback", "null pointer",
    "out of memory", "disk full", "permission denied",
]


class LokiService:
    """Fetch logs from Grafana Loki. Fails fast to mock if unavailable."""

    def __init__(self, config: dict[str, Any]):
        loki_config = config.get("loki", {})
        self.base_url = loki_config.get("url", "http://localhost:3100")
        self.timeout = 2  # Short - fail fast
        self.lookback_minutes = loki_config.get("lookback_minutes", 15)
        self._available: Optional[bool] = None  # None = not yet tested
        self._lock = threading.Lock()  # Prevent concurrent availability checks
        logger.info(f"📝 Loki service initialized: {self.base_url}")

    def _check_availability(self) -> bool:
        """Test if Loki is reachable once and cache the result."""
        if self._available is not None:
            return self._available
        with self._lock:
            # Re-check inside lock in case another thread just set it
            if self._available is not None:
                return self._available
            try:
                import httpx
                resp = httpx.get(
                    f"{self.base_url}/loki/api/v1/labels",
                    timeout=2,
                )
                self._available = resp.status_code == 200
            except Exception:
                self._available = False

            if self._available:
                logger.info(f"✅ Loki reachable at {self.base_url}")
            else:
                logger.warning(
                    f"⚠️ Loki not reachable at {self.base_url} — using mock logs"
                )
        return self._available

    def fetch_pod_logs(self, pod_name: str, namespace: str, limit: int = 100) -> list[str]:
        """
        Fetch logs for a pod from Loki, filtered for error keywords.
        Falls back instantly to mock logs if Loki is not available.
        """
        if not self._check_availability():
            return self._mock_logs(pod_name, namespace)

        try:
            import httpx
            logql = f'{{namespace="{namespace}", pod="{pod_name}"}}'
            end_time = datetime.utcnow()
            start_time = end_time - timedelta(minutes=self.lookback_minutes)

            params = {
                "query": logql,
                "start": str(int(start_time.timestamp() * 1e9)),
                "end": str(int(end_time.timestamp() * 1e9)),
                "limit": limit,
                "direction": "backward",
            }

            response = httpx.get(
                f"{self.base_url}/loki/api/v1/query_range",
                params=params,
                timeout=self.timeout,
            )

            if response.status_code != 200:
                return self._mock_logs(pod_name, namespace)

            data = response.json()
            logs = self._parse_response(data)
            filtered = self._filter_errors(logs)
            logger.debug(f"Loki: {len(logs)} logs, {len(filtered)} errors for {namespace}/{pod_name}")
            return filtered

        except Exception as e:
            logger.debug(f"Loki fetch error for {namespace}/{pod_name}: {e}")
            self._available = False
            return self._mock_logs(pod_name, namespace)

    def _parse_response(self, data: dict) -> list[str]:
        logs = []
        try:
            for stream in data.get("data", {}).get("result", []):
                for _ts, line in stream.get("values", []):
                    logs.append(line)
        except Exception:
            pass
        return logs

    def _filter_errors(self, logs: list[str]) -> list[str]:
        filtered = []
        for log in logs:
            if any(kw in log.lower() for kw in ERROR_KEYWORDS):
                filtered.append(log.strip())
        return filtered[:50]

    def _mock_logs(self, pod_name: str, namespace: str) -> list[str]:
        """Return realistic mock error logs based on pod name patterns."""
        name = pod_name.lower()

        if "order" in name:
            return [
                "2024-01-15 10:23:45 ERROR [order-service] Database connection failed: Connection refused to postgres:5432",
                "2024-01-15 10:23:46 EXCEPTION [order-service] java.sql.SQLException: Cannot connect to database",
                "2024-01-15 10:23:47 ERROR [order-service] Failed to process order ID 9847: timeout after 30s",
                "2024-01-15 10:23:48 FATAL [order-service] Critical: Out of memory - killing process",
                "2024-01-15 10:23:49 ERROR [order-service] CrashLoopBackOff: container exited with code 137 (OOMKilled)",
            ]
        elif "user-service" in name:
            return [
                "2024-01-15 10:20:11 ERROR [user-service] Authentication token validation failed for user_id=4821",
                "2024-01-15 10:20:35 WARNING [user-service] High memory usage detected: 89% of limit",
                "2024-01-15 10:21:02 ERROR [user-service] Redis connection timeout after 5000ms",
                "2024-01-15 10:21:18 EXCEPTION [user-service] KeyError: 'email' in profile endpoint handler",
            ]
        elif "ml" in name:
            return [
                "2024-01-15 10:15:30 ERROR [ml-inference] CUDA out of memory. Tried to allocate 2.5 GiB",
                "2024-01-15 10:15:31 ERROR [ml-inference] Model inference failed: RuntimeError tensor device mismatch",
                "2024-01-15 10:16:00 EXCEPTION [ml-inference] Traceback: NaN loss detected, stopping training",
            ]
        elif "worker" in name:
            return [
                "2024-01-15 10:18:44 ERROR [worker] Job queue connection failed: AMQP timeout",
                "2024-01-15 10:18:45 ERROR [worker] Failed to process job ID 556: serialization error",
            ]
        else:
            return []  # Healthy pods have no errors

    def close(self):
        pass