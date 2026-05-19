"""
Configuration Service
Loads and validates config.yaml and .env settings
"""

import logging
import os
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

from utils.logger import setup_logger

logger = setup_logger("config_service", logging.INFO)

# Load .env
load_dotenv()


class ConfigService:
    """Centralized configuration management."""

    @staticmethod
    def load_config(config_path: str = "config.yaml") -> dict[str, Any]:
        """Load and merge config.yaml with environment variables."""
        config_file = Path(config_path)

        if not config_file.exists():
            logger.warning(f"config.yaml not found at {config_path}, using defaults")
            config = ConfigService._default_config()
        else:
            with open(config_file, "r") as f:
                config = yaml.safe_load(f)
            logger.info(f"📄 Loaded configuration from {config_path}")

        # Override sensitive values from environment
        config = ConfigService._inject_env_vars(config)
        ConfigService._validate_config(config)

        return config

    @staticmethod
    def _default_config() -> dict[str, Any]:
        """Return default configuration."""
        return {
            "monitoring": {
                "interval_seconds": 30,
                "namespaces": ["default", "production", "staging"],
            },
            "protected_namespaces": ["kube-system", "monitoring", "kube-public"],
            "protected_pod_keywords": [
                "prometheus", "grafana", "loki", "etcd",
                "kube-proxy", "coredns", "apiserver",
                "controller-manager", "scheduler", "alertmanager",
            ],
            "thresholds": {
                "cpu_percent": 80.0,
                "memory_percent": 85.0,
                "restart_count": 5,
                "network_errors": 100,
            },
            "prometheus": {
                "url": "http://localhost:9090",
                "timeout": 10,
            },
            "loki": {
                "url": "http://localhost:3100",
                "timeout": 10,
                "lookback_minutes": 15,
            },
            "gemini": {
                "model": "gemini-pro",
                "max_tokens": 2048,
                "temperature": 0.3,
            },
            "sendgrid": {
                "from_email": "aiops@example.com",
                "to_email": "admin@example.com",
                "alert_on_restart": True,
            },
            "self_healing": {
                "enabled": True,
                "cooldown_seconds": 300,
                "max_restarts_per_hour": 3,
            },
        }

    @staticmethod
    def _inject_env_vars(config: dict) -> dict:
        """Override config values with environment variables."""
        # Gemini API key
        gemini_key = os.getenv("GEMINI_API_KEY")
        if gemini_key:
            config.setdefault("gemini", {})["api_key"] = gemini_key
            logger.info("✅ Gemini API key loaded from environment")
        else:
            logger.warning("⚠️ GEMINI_API_KEY not set - AI analysis will be disabled")

        # SendGrid API key
        sendgrid_key = os.getenv("SENDGRID_API_KEY")
        if sendgrid_key:
            config.setdefault("sendgrid", {})["api_key"] = sendgrid_key
            logger.info("✅ SendGrid API key loaded from environment")
        else:
            logger.warning("⚠️ SENDGRID_API_KEY not set - email alerts will be disabled")

        # Prometheus URL override
        prom_url = os.getenv("PROMETHEUS_URL")
        if prom_url:
            config.setdefault("prometheus", {})["url"] = prom_url

        # Loki URL override
        loki_url = os.getenv("LOKI_URL")
        if loki_url:
            config.setdefault("loki", {})["url"] = loki_url

        # Kubernetes config
        kubeconfig = os.getenv("KUBECONFIG")
        if kubeconfig:
            config["kubeconfig"] = kubeconfig

        return config

    @staticmethod
    def _validate_config(config: dict) -> None:
        """Validate critical configuration values."""
        required_keys = ["protected_namespaces", "thresholds", "prometheus", "loki"]
        for key in required_keys:
            if key not in config:
                raise ValueError(f"Missing required config key: {key}")

        # Validate thresholds
        thresholds = config.get("thresholds", {})
        for metric in ["cpu_percent", "memory_percent"]:
            val = thresholds.get(metric, 0)
            if not (0 < val <= 100):
                raise ValueError(f"Invalid threshold for {metric}: {val}")

        logger.info("✅ Configuration validated successfully")
