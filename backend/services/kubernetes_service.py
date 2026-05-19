"""
Kubernetes Service
Handles all Kubernetes cluster interactions including pod fetching,
restart operations, and scaling deployments.
"""

import logging
import os
import time
from typing import Any, Optional

from utils.logger import setup_logger

logger = setup_logger("kubernetes_service", logging.INFO)

# Try to import kubernetes client
try:
    from kubernetes import client, config
    from kubernetes.client.rest import ApiException
    KUBE_AVAILABLE = True
    logger.info("✅ Kubernetes client library available")
except ImportError:
    KUBE_AVAILABLE = False
    logger.warning("⚠️ Kubernetes client not installed - running in MOCK mode")


def _load_kube_config(kubeconfig_path: Optional[str] = None) -> bool:
    """Load Kubernetes configuration."""
    if not KUBE_AVAILABLE:
        return False

    try:
        # Try in-cluster config first (running inside K8s)
        try:
            config.load_incluster_config()
            logger.info("✅ Loaded in-cluster Kubernetes config")
            return True
        except config.ConfigException:
            pass

        # Fall back to kubeconfig file
        kubeconfig = kubeconfig_path or os.getenv("KUBECONFIG") or os.path.expanduser("~/.kube/config")
        config.load_kube_config(config_file=kubeconfig)
        logger.info(f"✅ Loaded kubeconfig from {kubeconfig}")
        return True

    except Exception as e:
        logger.error(f"❌ Failed to load Kubernetes config: {e}")
        return False


class KubernetesService:
    """Service for interacting with Kubernetes cluster."""

    MAX_RETRIES = 3
    RETRY_DELAY = 2  # seconds

    def __init__(self, config: dict[str, Any]):
        self.config = config
        self.protected_namespaces = set(config.get("protected_namespaces", []))
        self.protected_keywords = [kw.lower() for kw in config.get("protected_pod_keywords", [])]
        self.kube_available = _load_kube_config(config.get("kubeconfig"))
        self._v1_client = None
        self._apps_client = None

    def _get_v1_client(self):
        """Lazy-initialize CoreV1Api client."""
        if not self._v1_client and self.kube_available:
            try:
                self._v1_client = client.CoreV1Api()
            except Exception as e:
                logger.error(f"Failed to initialize CoreV1Api: {e}")
        return self._v1_client

    def _get_apps_client(self):
        """Lazy-initialize AppsV1Api client."""
        if not self._apps_client and self.kube_available:
            try:
                self._apps_client = client.AppsV1Api()
            except Exception as e:
                logger.error(f"Failed to initialize AppsV1Api: {e}")
        return self._apps_client

    def is_protected(self, namespace: str, pod_name: str) -> bool:
        """Check if a pod is protected from automated actions."""
        if namespace in self.protected_namespaces:
            return True
        pod_lower = pod_name.lower()
        for keyword in self.protected_keywords:
            if keyword in pod_lower:
                return True
        return False

    def fetch_all_pods(self) -> list[dict[str, Any]]:
        """
        Fetch ALL pods across all namespaces.
        Returns fresh data every call - NO caching.
        """
        if not self.kube_available:
            logger.info("🔧 Kubernetes unavailable - returning mock pod data")
            return self._mock_pods()

        v1 = self._get_v1_client()
        if not v1:
            logger.error("CoreV1Api client unavailable")
            return self._mock_pods()

        for attempt in range(self.MAX_RETRIES):
            try:
                logger.debug(f"Fetching pods from cluster (attempt {attempt + 1})")
                pod_list = v1.list_pod_for_all_namespaces(watch=False, timeout_seconds=15)
                
                pods = []
                for pod in pod_list.items:
                    pod_data = self._extract_pod_data(pod)
                    pods.append(pod_data)

                logger.info(f"📋 Fetched {len(pods)} pods from cluster")
                return pods

            except ApiException as e:
                logger.error(f"Kubernetes API error fetching pods (attempt {attempt + 1}): {e.status} - {e.reason}")
                if attempt < self.MAX_RETRIES - 1:
                    time.sleep(self.RETRY_DELAY * (attempt + 1))
            except Exception as e:
                logger.error(f"Unexpected error fetching pods (attempt {attempt + 1}): {e}")
                if attempt < self.MAX_RETRIES - 1:
                    time.sleep(self.RETRY_DELAY)

        logger.warning("All retry attempts failed for pod fetch - using mock data")
        return self._mock_pods()

    def _extract_pod_data(self, pod) -> dict[str, Any]:
        """Extract relevant data from a Kubernetes pod object."""
        namespace = pod.metadata.namespace
        name = pod.metadata.name
        
        # Calculate restart count across all containers
        restart_count = 0
        containers = []
        if pod.status.container_statuses:
            for cs in pod.status.container_statuses:
                restart_count += cs.restart_count or 0
                containers.append(cs.name)

        phase = pod.status.phase or "Unknown"
        
        return {
            "name": name,
            "namespace": namespace,
            "phase": phase,
            "is_protected": self.is_protected(namespace, name),
            "restart_count": restart_count,
            "node_name": pod.spec.node_name,
            "containers": containers,
            "pod_ip": pod.status.pod_ip,
            "creation_timestamp": str(pod.metadata.creation_timestamp) if pod.metadata.creation_timestamp else None,
        }

    def restart_pod(self, namespace: str, pod_name: str) -> tuple[bool, str]:
        """
        Restart a pod by deleting it (Kubernetes will recreate it).
        SAFETY: Never restarts protected pods.
        """
        if self.is_protected(namespace, pod_name):
            msg = f"🛡️ BLOCKED: Attempted to restart protected pod {namespace}/{pod_name}"
            logger.warning(msg)
            return False, msg

        if not self.kube_available:
            logger.info(f"🔧 MOCK: Would restart pod {namespace}/{pod_name}")
            return True, f"Mock restart of {namespace}/{pod_name}"

        v1 = self._get_v1_client()
        if not v1:
            return False, "Kubernetes client unavailable"

        for attempt in range(self.MAX_RETRIES):
            try:
                v1.delete_namespaced_pod(
                    name=pod_name,
                    namespace=namespace,
                    body=client.V1DeleteOptions(grace_period_seconds=30),
                )
                msg = f"✅ Restarted pod {namespace}/{pod_name}"
                logger.info(msg)
                return True, msg

            except ApiException as e:
                if e.status == 404:
                    msg = f"Pod {namespace}/{pod_name} not found (may have already restarted)"
                    logger.warning(msg)
                    return False, msg
                logger.error(f"API error restarting pod (attempt {attempt + 1}): {e.reason}")
                if attempt < self.MAX_RETRIES - 1:
                    time.sleep(self.RETRY_DELAY)
            except Exception as e:
                logger.error(f"Error restarting pod (attempt {attempt + 1}): {e}")
                if attempt < self.MAX_RETRIES - 1:
                    time.sleep(self.RETRY_DELAY)

        return False, f"Failed to restart pod {namespace}/{pod_name} after {self.MAX_RETRIES} attempts"

    def scale_deployment(self, namespace: str, deployment_name: str, replicas: int) -> tuple[bool, str]:
        """
        Scale a deployment.
        SAFETY: Never scales in protected namespaces.
        """
        if namespace in self.protected_namespaces:
            msg = f"🛡️ BLOCKED: Attempted to scale deployment in protected namespace {namespace}"
            logger.warning(msg)
            return False, msg

        if not self.kube_available:
            logger.info(f"🔧 MOCK: Would scale {namespace}/{deployment_name} to {replicas} replicas")
            return True, f"Mock scale of {namespace}/{deployment_name} to {replicas}"

        apps = self._get_apps_client()
        if not apps:
            return False, "Kubernetes apps client unavailable"

        try:
            # Get current deployment
            deployment = apps.read_namespaced_deployment(
                name=deployment_name,
                namespace=namespace,
            )
            
            # Update replicas
            deployment.spec.replicas = replicas
            apps.patch_namespaced_deployment(
                name=deployment_name,
                namespace=namespace,
                body=deployment,
            )
            
            msg = f"✅ Scaled deployment {namespace}/{deployment_name} to {replicas} replicas"
            logger.info(msg)
            return True, msg

        except ApiException as e:
            msg = f"❌ Failed to scale deployment: {e.reason}"
            logger.error(msg)
            return False, msg
        except Exception as e:
            msg = f"❌ Unexpected error scaling deployment: {e}"
            logger.error(msg)
            return False, msg

    def _mock_pods(self) -> list[dict[str, Any]]:
        """Generate realistic mock pod data for development/testing."""
        import random
        
        mock_pods = [
            # Protected pods
            {"name": "prometheus-0", "namespace": "monitoring", "phase": "Running", "is_protected": True, "restart_count": 0, "node_name": "node-1", "containers": ["prometheus"], "pod_ip": "10.0.0.10"},
            {"name": "grafana-6d4b7c9f8-xk2pq", "namespace": "monitoring", "phase": "Running", "is_protected": True, "restart_count": 0, "node_name": "node-1", "containers": ["grafana"], "pod_ip": "10.0.0.11"},
            {"name": "loki-0", "namespace": "monitoring", "phase": "Running", "is_protected": True, "restart_count": 0, "node_name": "node-2", "containers": ["loki"], "pod_ip": "10.0.0.12"},
            {"name": "coredns-787d4945fb-9r8nv", "namespace": "kube-system", "phase": "Running", "is_protected": True, "restart_count": 0, "node_name": "node-1", "containers": ["coredns"], "pod_ip": "10.0.0.2"},
            {"name": "kube-proxy-8kxmn", "namespace": "kube-system", "phase": "Running", "is_protected": True, "restart_count": 0, "node_name": "node-2", "containers": ["kube-proxy"], "pod_ip": "10.0.0.3"},
            # Application pods
            {"name": "api-gateway-7f8d9b6c5-q4wrt", "namespace": "production", "phase": "Running", "is_protected": False, "restart_count": random.randint(0, 2), "node_name": "node-1", "containers": ["api-gateway", "envoy"], "pod_ip": "10.0.1.10"},
            {"name": "user-service-5b9f7c8d4-mn3pv", "namespace": "production", "phase": "Running", "is_protected": False, "restart_count": random.randint(0, 8), "node_name": "node-2", "containers": ["user-service"], "pod_ip": "10.0.1.11"},
            {"name": "order-service-6c8d7e9f3-kl2rt", "namespace": "production", "phase": "CrashLoopBackOff", "is_protected": False, "restart_count": random.randint(5, 15), "node_name": "node-1", "containers": ["order-service"], "pod_ip": "10.0.1.12"},
            {"name": "payment-svc-4f7e8d9c2-pq5wm", "namespace": "production", "phase": "Running", "is_protected": False, "restart_count": random.randint(0, 3), "node_name": "node-3", "containers": ["payment-svc", "metrics-exporter"], "pod_ip": "10.0.1.13"},
            {"name": "notification-svc-8a9b7c6d5-yz1kv", "namespace": "production", "phase": "Running", "is_protected": False, "restart_count": 0, "node_name": "node-2", "containers": ["notification-svc"], "pod_ip": "10.0.1.14"},
            {"name": "redis-master-0", "namespace": "production", "phase": "Running", "is_protected": False, "restart_count": 0, "node_name": "node-3", "containers": ["redis"], "pod_ip": "10.0.1.20"},
            {"name": "postgres-0", "namespace": "production", "phase": "Running", "is_protected": False, "restart_count": random.randint(0, 1), "node_name": "node-1", "containers": ["postgres"], "pod_ip": "10.0.1.21"},
            {"name": "frontend-app-3e4f5g6h7-ab8cd", "namespace": "default", "phase": "Running", "is_protected": False, "restart_count": 0, "node_name": "node-2", "containers": ["nginx", "frontend"], "pod_ip": "10.0.2.10"},
            {"name": "worker-job-9h8g7f6e5-wx3yz", "namespace": "default", "phase": "Pending", "is_protected": False, "restart_count": 0, "node_name": None, "containers": ["worker"], "pod_ip": None},
            {"name": "ml-inference-2d3e4f5g6-rs7tu", "namespace": "staging", "phase": "Running", "is_protected": False, "restart_count": random.randint(2, 10), "node_name": "node-3", "containers": ["ml-model", "preprocessor"], "pod_ip": "10.0.3.10"},
        ]
        
        # Ensure protected flags are correct
        for pod in mock_pods:
            pod["is_protected"] = self.is_protected(pod["namespace"], pod["name"])
            pod.setdefault("creation_timestamp", None)
        
        return mock_pods
