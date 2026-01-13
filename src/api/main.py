"""FastAPI application main entry point."""

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from src.config import get_settings
from src.api.routes import negotiations


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    """Application lifespan manager.

    Args:
        app: FastAPI application

    Yields:
        None
    """
    # Startup
    from src.logging_config import setup_logging, setup_llm_logging
    from src.tracing import init_tracing, shutdown_tracing
    
    # Initialize file-based logging
    log_file = setup_logging(log_dir="logs", log_level="DEBUG")
    
    # Initialize separate LLM logging
    llm_log_file = setup_llm_logging(log_dir="logs")
    
    # Initialize distributed tracing
    init_tracing()
    
    print("=" * 60)
    print("Starting RCI Agent Negotiation System")
    print("=" * 60)
    settings = get_settings()
    print(f"LLM Enabled: {settings.llm_enabled}")
    print(f"Model: {settings.gemini_model}")
    print(f"Environment: {settings.app_env}")
    print(f"Tracing Enabled: {settings.otel_enabled}")
    print(f"Main Log File: {log_file}")
    print(f"LLM Log File: {llm_log_file}")
    print()

    yield

    # Shutdown
    print("\nShutting down RCI Agent Negotiation System...")
    shutdown_tracing()


# Create FastAPI app
settings = get_settings()

app = FastAPI(
    title="RCI Agent Negotiation API",
    description="Multi-agent LLM-augmented negotiation system for timeshare exchanges",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Health check endpoint
@app.get("/health")
async def health_check() -> JSONResponse:
    """Health check endpoint.

    Returns:
        Health status
    """
    settings = get_settings()
    return JSONResponse(
        {
            "status": "healthy",
            "service": "rci-agent-negotiation",
            "version": "0.1.0",
            "llm_enabled": settings.llm_enabled,
        }
    )


# Include routers
app.include_router(negotiations.router, prefix="/api/v1", tags=["negotiations"])


# Root endpoint
@app.get("/")
async def root() -> JSONResponse:
    """Root endpoint.

    Returns:
        Welcome message
    """
    return JSONResponse(
        {
            "message": "RCI Agent Negotiation API",
            "version": "0.1.0",
            "docs": "/docs",
            "health": "/health",
        }
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "src.api.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.debug,
    )
