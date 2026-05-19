"""
Data Models and Schemas
Pydantic models for API request/response validation
"""

from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class PodStatus(str, Enum):
    HEALTHY = "healthy"
    WARNING = "warning"
    CRITICAL = "critical"
    UNKNOWN = "unknown"
    PROTECTED = "protected"


class ActionType(str, Enum):
    RESTART = "restart"
    SCALE = "scale"
    ALERT = "alert"
    SKIPPED = "skipped"


class PodMetrics(BaseModel):
    cpu_percent: float = Field(default=0.0, description="CPU usage percentage")
    memory_percent: float = Field(default=0.0, description="Memory usage percentage")
    memory_mb: float = Field(default=0.0, description="Memory usage in MB")
    network_rx_bytes: float = Field(default=0.0, description="Network received bytes")
    network_tx_bytes: float = Field(default=0.0, description="Network transmitted bytes")
    network_errors: float = Field(default=0.0, description="Network error count")
    disk_read_bytes: float = Field(default=0.0, description="Disk read bytes")
    disk_write_bytes: float = Field(default=0.0, description="Disk write bytes")
    restart_count: int = Field(default=0, description="Pod restart count")


class AIAnalysis(BaseModel):
    root_cause: str = Field(default="No issues detected")
    impact: str = Field(default="No impact")
    possible_fix: str = Field(default="No action required")
    analyzed_at: Optional[datetime] = None
    raw_response: Optional[str] = None


class HealingAction(BaseModel):
    action_type: ActionType
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    reason: str
    success: bool = True
    error_message: Optional[str] = None
    triggered_by: str = Field(default="auto-healing")


class PodInfo(BaseModel):
    name: str
    namespace: str
    status: PodStatus = PodStatus.UNKNOWN
    phase: str = Field(default="Unknown")
    is_protected: bool = False
    metrics: PodMetrics = Field(default_factory=PodMetrics)
    ai_analysis: Optional[AIAnalysis] = None
    actions_taken: list[HealingAction] = Field(default_factory=list)
    error_logs: list[str] = Field(default_factory=list)
    last_updated: datetime = Field(default_factory=datetime.utcnow)
    node_name: Optional[str] = None
    containers: list[str] = Field(default_factory=list)


class MonitoringState(BaseModel):
    is_running: bool = False
    started_at: Optional[datetime] = None
    stopped_at: Optional[datetime] = None
    cycle_count: int = 0
    last_cycle_at: Optional[datetime] = None
    total_pods: int = 0
    protected_pods: int = 0
    healthy_pods: int = 0
    warning_pods: int = 0
    critical_pods: int = 0
    total_actions_taken: int = 0
    errors_encountered: int = 0


class MonitoringResponse(BaseModel):
    status: str
    message: str
    monitoring_state: MonitoringState


class PodsResponse(BaseModel):
    pods: list[PodInfo]
    total: int
    monitoring_state: MonitoringState
    fetched_at: datetime = Field(default_factory=datetime.utcnow)


class PodDetailResponse(BaseModel):
    pod: PodInfo
    logs: list[str]
    ai_analysis: Optional[AIAnalysis]
    actions_taken: list[HealingAction]
    fetched_at: datetime = Field(default_factory=datetime.utcnow)


class HealthResponse(BaseModel):
    status: str
    version: str = "1.0.0"
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    services: dict[str, Any] = Field(default_factory=dict)
