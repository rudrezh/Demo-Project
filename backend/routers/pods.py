"""
Pods Router
Endpoints to retrieve pod data, metrics, logs, and AI analysis.
"""

import logging
from datetime import datetime

from fastapi import APIRouter, HTTPException, Request

from models.schemas import PodDetailResponse, PodInfo, PodsResponse
from utils.logger import setup_logger

logger = setup_logger("pods_router", logging.INFO)

router = APIRouter()


def _get_monitoring_service(request: Request):
    """Extract monitoring service from app state."""
    svc = getattr(request.app.state, "monitoring_service", None)
    if not svc:
        raise HTTPException(status_code=503, detail="Monitoring service not initialized")
    return svc


@router.get("/pods", response_model=PodsResponse)
async def get_all_pods(request: Request):
    """
    Get latest pod list with metrics and status.
    Returns dynamically refreshed data - always shows current state.
    """
    svc = _get_monitoring_service(request)
    pods = svc.get_all_pods()

    return PodsResponse(
        pods=pods,
        total=len(pods),
        monitoring_state=svc.state,
        fetched_at=datetime.utcnow(),
    )


@router.get("/pod/{namespace}/{pod_name}", response_model=PodDetailResponse)
async def get_pod_detail(namespace: str, pod_name: str, request: Request):
    """
    Get detailed information for a specific pod.
    Includes logs, AI analysis, and action history.
    """
    svc = _get_monitoring_service(request)
    pod = svc.get_pod(namespace, pod_name)

    if not pod:
        raise HTTPException(
            status_code=404,
            detail=f"Pod {namespace}/{pod_name} not found. It may have been deleted or not yet discovered.",
        )

    return PodDetailResponse(
        pod=pod,
        logs=pod.error_logs,
        ai_analysis=pod.ai_analysis,
        actions_taken=pod.actions_taken,
        fetched_at=datetime.utcnow(),
    )


@router.get("/pods/summary")
async def get_pods_summary(request: Request):
    """Quick summary of pod health distribution."""
    svc = _get_monitoring_service(request)
    state = svc.state
    
    return {
        "total": state.total_pods,
        "healthy": state.healthy_pods,
        "warning": state.warning_pods,
        "critical": state.critical_pods,
        "protected": state.protected_pods,
        "monitoring_active": state.is_running,
        "last_updated": state.last_cycle_at,
    }
