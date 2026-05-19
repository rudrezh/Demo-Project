"""
AIOps Self-Heal and Log Analysis System
Main FastAPI Application Entry Point
"""

import logging
import sys
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routers import monitoring, pods, health
from services.config_service import ConfigService
from services.monitoring_service import MonitoringService
from utils.logger import setup_logger

# Initialize structured logger
logger = setup_logger("main", logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifespan - startup and shutdown."""
    logger.info("🚀 AIOps Self-Heal System starting up...")
    
    # Load configuration
    try:
        config = ConfigService.load_config()
        app.state.config = config
        logger.info("✅ Configuration loaded successfully")
    except Exception as e:
        logger.error(f"❌ Failed to load configuration: {e}")
        sys.exit(1)

    # Initialize monitoring service
    app.state.monitoring_service = MonitoringService(config)
    logger.info("✅ Monitoring service initialized")

    yield

    # Shutdown
    logger.info("🛑 Shutting down AIOps Self-Heal System...")
    if hasattr(app.state, "monitoring_service"):
        await app.state.monitoring_service.stop()
    logger.info("✅ Graceful shutdown complete")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title="AIOps Self-Heal and Log Analysis System",
        description="Production-grade Kubernetes monitoring with AI-powered self-healing",
        version="1.0.0",
        lifespan=lifespan,
    )

    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # In production, restrict to your frontend domain
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Register routers
    app.include_router(health.router, tags=["Health"])
    app.include_router(monitoring.router, prefix="/api/v1", tags=["Monitoring"])
    app.include_router(pods.router, prefix="/api/v1", tags=["Pods"])

    logger.info("✅ FastAPI application configured")
    return app


app = create_app()

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=False,
        log_level="info",
        access_log=True,
    )
