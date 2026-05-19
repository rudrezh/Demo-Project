"""
Prometheus Metrics Service
Fetches pod-level metrics from Prometheus for CPU, Memory, Network, and Disk.
Falls back to mock data immediately if Prometheus is unreachable.
"""

import logging
import random
import threading
import time
from typing import Any, Optional

from models.schemas import PodMetrics
from utils.logger import setup_logger

logger = setup_logger("prometheus_service", logging.INFO)


class PrometheusService:
    """Fetch metrics from Prometheus. Fails fast to mock if unavailable."""

    def __init__(self, config: dict[str, Any]):
        self.base_url = config.get("prometheus", {}).get("url", "http://localhost:9090")
        self.timeout = 2  # Short - fail fast, don't block the cycle
        self._available: Optional[bool] = None  # None = not yet tested
        self._lock = threading.Lock()  # Prevent concurrent availability checks
        logger.info(f"📊 Prometheus service initialized: {self.base_url}")

    def _check_availability(self) -> bool:
        """Test if Prometheus is reachable once and cache the result."""
        if self._available is not None:
            return self._available
        with self._lock:
            # Re-check inside lock in case another thread just set it
            if self._available is not None:
                return self._available
            try:
                import httpx
                resp = httpx.get(
                    f"{self.base_url}/api/v1/query",
                    params={"query": "up"},
                    timeout=2,
                )
                self._available = resp.status_code == 200
            except Exception:
                self._available = False

            if self._available:
                logger.info(f"✅ Prometheus reachable at {self.base_url}")
            else:
                logger.warning(
                    f"⚠️ Prometheus not reachable at {self.base_url} — using mock metrics"
                )
        return self._available

    def _query(self, promql: str) -> Optional[list]:
        """Run a PromQL query. Returns None if unavailable."""
        if not self._check_availability():
            return None
        try:
            import httpx
            response = httpx.get(
                f"{self.base_url}/api/v1/query",
                params={"query": promql},
                timeout=self.timeout,
            )
            if response.status_code == 200:
                data = response.json()
                if data.get("status") == "success":
                    return data.get("data", {}).get("result", [])
            return None
        except Exception:
            self._available = False
            return None

    def get_pod_metrics(self, pod_name: str, namespace: str) -> PodMetrics:
        """
        Fetch all metrics for a pod.
        Falls back instantly to mock data if Prometheus is not available.
        """
        if not self._check_availability():
            return self._mock_metrics(pod_name)

        try:
            def val(results):
                return self._extract_value(results, pod_name, namespace)

            cpu_percent  = val(self._query(f'rate(container_cpu_usage_seconds_total{{pod="{pod_name}",namespace="{namespace}",container!=""}}[5m]) * 100'))
            memory_bytes = val(self._query(f'container_memory_usage_bytes{{pod="{pod_name}",namespace="{namespace}",container!=""}}'))
            mem_limit    = val(self._query(f'container_spec_memory_limit_bytes{{pod="{pod_name}",namespace="{namespace}",container!=""}}'))
            net_rx       = val(self._query(f'rate(container_network_receive_bytes_total{{pod="{pod_name}",namespace="{namespace}"}}[5m])'))
            net_tx       = val(self._query(f'rate(container_network_transmit_bytes_total{{pod="{pod_name}",namespace="{namespace}"}}[5m])'))
            net_errors   = val(self._query(f'rate(container_network_receive_errors_total{{pod="{pod_name}",namespace="{namespace}"}}[5m])'))
            disk_read    = val(self._query(f'rate(container_fs_reads_bytes_total{{pod="{pod_name}",namespace="{namespace}"}}[5m])'))
            disk_write   = val(self._query(f'rate(container_fs_writes_bytes_total{{pod="{pod_name}",namespace="{namespace}"}}[5m])'))

            memory_percent = (memory_bytes / mem_limit * 100) if mem_limit > 0 else 0.0
            memory_mb = memory_bytes / (1024 * 1024)

            # If all zeros, no data for this pod → use mock
            if all(v == 0.0 for v in [cpu_percent, memory_bytes, net_rx]):
                return self._mock_metrics(pod_name)

            return PodMetrics(
                cpu_percent=round(min(cpu_percent, 100.0), 2),
                memory_percent=round(min(memory_percent, 100.0), 2),
                memory_mb=round(memory_mb, 2),
                network_rx_bytes=round(net_rx, 2),
                network_tx_bytes=round(net_tx, 2),
                network_errors=round(net_errors, 2),
                disk_read_bytes=round(disk_read, 2),
                disk_write_bytes=round(disk_write, 2),
            )
        except Exception as e:
            logger.debug(f"Metrics error for {namespace}/{pod_name}: {e}")
            return self._mock_metrics(pod_name)

    def _extract_value(self, results: Optional[list], pod_name: str, namespace: str) -> float:
        if not results:
            return 0.0
        for result in results:
            labels = result.get("metric", {})
            if labels.get("pod") == pod_name and labels.get("namespace") == namespace:
                try:
                    return float(result.get("value", [0, 0])[1])
                except (IndexError, ValueError, TypeError):
                    return 0.0
        return 0.0

    def _mock_metrics(self, pod_name: str) -> PodMetrics:
        """Realistic mock metrics that slowly fluctuate over time."""
        seed = hash(pod_name) % 1000
        r = random.Random(seed + int(time.time() / 30))

        if "order" in pod_name.lower():
            cpu, memory = r.uniform(85, 99), r.uniform(88, 99)
        elif "user-service" in pod_name.lower():
            cpu, memory = r.uniform(70, 95), r.uniform(75, 92)
        elif "ml" in pod_name.lower() or "worker" in pod_name.lower():
            cpu, memory = r.uniform(60, 90), r.uniform(55, 85)
        elif "redis" in pod_name.lower() or "postgres" in pod_name.lower():
            cpu, memory = r.uniform(10, 35), r.uniform(40, 70)
        else:
            cpu, memory = r.uniform(5, 45), r.uniform(10, 55)

        return PodMetrics(
            cpu_percent=round(cpu, 2),
            memory_percent=round(memory, 2),
            memory_mb=round(memory * 5.12, 2),
            network_rx_bytes=round(r.uniform(1000, 50000), 2),
            network_tx_bytes=round(r.uniform(500, 25000), 2),
            network_errors=round(r.uniform(0, 10), 2),
            disk_read_bytes=round(r.uniform(0, 10000), 2),
            disk_write_bytes=round(r.uniform(0, 5000), 2),
        )

    def close(self):
        pass