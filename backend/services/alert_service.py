"""
Alert Service
Sends email notifications via SendGrid for critical pod events.
"""

import logging
from typing import Any, Optional

from utils.logger import setup_logger
from models.schemas import HealingAction, PodInfo

logger = setup_logger("alert_service", logging.INFO)

try:
    from sendgrid import SendGridAPIClient
    from sendgrid.helpers.mail import Mail
    SENDGRID_AVAILABLE = True
    logger.info("✅ SendGrid library available")
except ImportError:
    SENDGRID_AVAILABLE = False
    logger.warning("⚠️ sendgrid library not installed - email alerts disabled")


class AlertService:
    """Send email alerts for critical pod events."""

    def __init__(self, config: dict[str, Any]):
        self.config = config
        sendgrid_config = config.get("sendgrid", {})
        self.api_key = sendgrid_config.get("api_key")
        self.from_email = sendgrid_config.get("from_email", "aiops@example.com")
        self.to_email = sendgrid_config.get("to_email", "admin@example.com")
        self.alert_on_restart = sendgrid_config.get("alert_on_restart", True)
        self.client = None
        
        if SENDGRID_AVAILABLE and self.api_key:
            try:
                self.client = SendGridAPIClient(self.api_key)
                logger.info("✅ SendGrid alert service initialized")
            except Exception as e:
                logger.error(f"❌ SendGrid initialization failed: {e}")
        else:
            if not self.api_key:
                logger.warning("⚠️ SendGrid API key not configured - email alerts disabled")

    def send_healing_alert(self, pod: PodInfo, action: HealingAction) -> bool:
        """Send an email alert when a healing action is taken."""
        if not self.alert_on_restart:
            return True

        subject = f"[AIOps] Auto-Heal Action: {action.action_type.value.upper()} - {pod.namespace}/{pod.name}"
        
        html_content = f"""
        <h2>🔧 AIOps Self-Heal Action Triggered</h2>
        <table border="1" cellpadding="8" style="border-collapse: collapse;">
            <tr><th>Field</th><th>Value</th></tr>
            <tr><td>Pod</td><td>{pod.namespace}/{pod.name}</td></tr>
            <tr><td>Action</td><td>{action.action_type.value.upper()}</td></tr>
            <tr><td>Reason</td><td>{action.reason}</td></tr>
            <tr><td>Status</td><td>{'✅ Success' if action.success else '❌ Failed'}</td></tr>
            <tr><td>Timestamp</td><td>{action.timestamp.isoformat()}</td></tr>
        </table>
        <h3>Current Metrics</h3>
        <ul>
            <li>CPU: {pod.metrics.cpu_percent:.1f}%</li>
            <li>Memory: {pod.metrics.memory_percent:.1f}%</li>
            <li>Restart Count: {pod.metrics.restart_count}</li>
        </ul>
        {'<h3>Error Message</h3><p>' + action.error_message + '</p>' if action.error_message else ''}
        <p><small>Sent by AIOps Self-Heal System</small></p>
        """

        return self._send_email(subject, html_content)

    def send_critical_alert(self, pod: PodInfo, message: str) -> bool:
        """Send a critical alert for a pod."""
        subject = f"[AIOps] 🚨 CRITICAL: {pod.namespace}/{pod.name}"
        
        html_content = f"""
        <h2>🚨 Critical Pod Alert</h2>
        <p><strong>Pod:</strong> {pod.namespace}/{pod.name}</p>
        <p><strong>Message:</strong> {message}</p>
        <h3>Metrics</h3>
        <ul>
            <li>CPU: {pod.metrics.cpu_percent:.1f}%</li>
            <li>Memory: {pod.metrics.memory_percent:.1f}%</li>
            <li>Restarts: {pod.metrics.restart_count}</li>
        </ul>
        <p><small>AIOps Self-Heal System</small></p>
        """

        return self._send_email(subject, html_content)

    def _send_email(self, subject: str, html_content: str) -> bool:
        """Send email via SendGrid."""
        if not self.client:
            logger.info(f"📧 MOCK Email: {subject}")
            return True

        try:
            message = Mail(
                from_email=self.from_email,
                to_emails=self.to_email,
                subject=subject,
                html_content=html_content,
            )
            
            response = self.client.send(message)
            
            if response.status_code in (200, 202):
                logger.info(f"✅ Alert email sent: {subject[:60]}")
                return True
            else:
                logger.error(f"❌ SendGrid returned status {response.status_code}")
                return False

        except Exception as e:
            logger.error(f"❌ Failed to send alert email: {e}")
            return False
