"""
Health Router
Provides health check endpoints for the service.
"""

import logging
from datetime import datetime

from fastapi import APIRouter, Request

from models.schemas import HealthResponse
from utils.logger import setup_logger

logger = setup_logger("health_router", logging.INFO)

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health_check(request: Request):
    """System health check endpoint."""
    monitoring_service = getattr(request.app.state, "monitoring_service", None)
    
    services = {
        "api": "up",
        "monitoring": "running" if (monitoring_service and monitoring_service.is_running) else "stopped",
    }

    return HealthResponse(
        status="healthy",
        timestamp=datetime.utcnow(),
        services=services,
    )
