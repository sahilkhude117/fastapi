import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from app.config.settings import settings
from app.core.logging_config import configure_logging, get_logger
from app.adapters.discord_adapter import DiscordAdapter
from app.services.message_service import MessageService
from app.models.message_models import MessageRequest, MessageResponse

# Configure logging
configure_logging()
logger = get_logger(__name__)

# Global instances
discord_adapter: DiscordAdapter = None
message_service: MessageService = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """FastAPI lifespan context manager for startup and shutdown."""
    global discord_adapter, message_service
    
    # Startup
    logger.info("Starting FastAPI application")
    
    try:
        # Initialize services
        message_service = MessageService()
        discord_adapter = DiscordAdapter()
        
        # Start Discord bot in background
        discord_task = asyncio.create_task(discord_adapter.start())
        
        logger.info("Application started successfully")
        yield
        
    except Exception as e:
        logger.error("Failed to start application", error=str(e))
        raise
    
    finally:
        # Shutdown
        logger.info("Shutting down application")
        
        if discord_adapter:
            await discord_adapter.stop()
        
        logger.info("Application shutdown complete")


# FastAPI application
app = FastAPI(
    title="AI Discord Bot API",
    description="FastAPI application with Discord bot integration and OpenAI",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if settings.environment == "development" else [],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Health check models
class HealthResponse(BaseModel):
    status: str
    environment: str
    services: dict


@app.get("/", response_model=dict)
async def root():
    """Root endpoint."""
    return {
        "message": "AI Discord Bot API",
        "status": "running",
        "environment": settings.environment
    }


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    try:
        services_status = {}
        
        # Check message service
        if message_service:
            services_status["message_service"] = await message_service.health_check()
        else:
            services_status["message_service"] = False
        
        # Check Discord bot
        if discord_adapter:
            services_status["discord_bot"] = await discord_adapter.health_check()
        else:
            services_status["discord_bot"] = False
        
        # Overall status
        overall_status = "healthy" if all(services_status.values()) else "degraded"
        
        return {
            "status": overall_status,
            "environment": settings.environment,
            "services": services_status
        }
        
    except Exception as e:
        logger.error("Health check failed", error=str(e))
        raise HTTPException(status_code=500, detail="Health check failed")


@app.post("/api/message", response_model=MessageResponse)
async def process_message(message_request: MessageRequest):
    """
    Process a message through the AI system.
    
    This endpoint allows external systems to send messages for processing.
    """
    try:
        if not message_service:
            raise HTTPException(status_code=503, detail="Message service not available")
        
        logger.info(
            "Processing API message request",
            user_id=message_request.user_id,
            platform=message_request.platform
        )
        
        response = await message_service.handle_message(message_request)
        
        if not response:
            raise HTTPException(status_code=204, detail="No response generated")
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            "Failed to process API message",
            user_id=message_request.user_id,
            error=str(e)
        )
        raise HTTPException(status_code=500, detail="Message processing failed")


@app.get("/api/stats")
async def get_stats():
    """Get basic application statistics."""
    try:
        stats = {
            "environment": settings.environment,
            "bot_status": "connected" if discord_adapter and await discord_adapter.health_check() else "disconnected",
            "ai_service_status": "available" if message_service and await message_service.health_check() else "unavailable"
        }
        
        # Add Discord-specific stats if available
        if discord_adapter and discord_adapter.bot.is_ready():
            stats.update({
                "guild_count": len(discord_adapter.bot.guilds),
                "bot_name": discord_adapter.bot.user.name if discord_adapter.bot.user else "Unknown"
            })
        
        return stats
        
    except Exception as e:
        logger.error("Failed to get stats", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to retrieve stats")


if __name__ == "__main__":
    import uvicorn
    
    logger.info(
        "Starting application",
        host=settings.api_host,
        port=settings.api_port,
        environment=settings.environment
    )
    
    uvicorn.run(
        "app.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.environment == "development",
        log_config=None  # Use our custom logging
    )