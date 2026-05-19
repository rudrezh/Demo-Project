"""
Monitoring Router
Endpoints to start/stop monitoring and get monitoring state.
"""

import logging

from fastapi import APIRouter, HTTPException, Request

from models.schemas import MonitoringResponse, MonitoringState
from utils.logger import setup_logger

logger = setup_logger("monitoring_router", logging.INFO)

router = APIRouter()


def _get_monitoring_service(request: Request):
    """Extract monitoring service from app state."""
    svc = getattr(request.app.state, "monitoring_service", None)
    if not svc:
        raise HTTPException(status_code=503, detail="Monitoring service not initialized")
    return svc


@router.post("/start-monitoring", response_model=MonitoringResponse)
async def start_monitoring(request: Request):
    """Start the monitoring loop."""
    svc = _get_monitoring_service(request)
    
    if svc.is_running:
        return MonitoringResponse(
            status="already_running",
            message="Monitoring is already active",
            monitoring_state=svc.state,
        )

    success = await svc.start()
    
    if success:
        logger.info("▶️ Monitoring started via API")
        return MonitoringResponse(
            status="started",
            message="Monitoring loop started successfully",
            monitoring_state=svc.state,
        )
    else:
        raise HTTPException(status_code=500, detail="Failed to start monitoring")


@router.post("/stop-monitoring", response_model=MonitoringResponse)
async def stop_monitoring(request: Request):
    """Stop the monitoring loop."""
    svc = _get_monitoring_service(request)
    
    if not svc.is_running:
        return MonitoringResponse(
            status="already_stopped",
            message="Monitoring is not currently active",
            monitoring_state=svc.state,
        )

    success = await svc.stop()
    
    if success:
        logger.info("⏹️ Monitoring stopped via API")
        return MonitoringResponse(
            status="stopped",
            message="Monitoring loop stopped successfully",
            monitoring_state=svc.state,
        )
    else:
        raise HTTPException(status_code=500, detail="Failed to stop monitoring")


@router.get("/monitoring-state", response_model=MonitoringState)
async def get_monitoring_state(request: Request):
    """Get current monitoring state and statistics."""
    svc = _get_monitoring_service(request)
    return svc.state
