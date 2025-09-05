from typing import Optional
from app.models.message_models import MessageRequest, MessageResponse, MessageType
from app.services.ai_service import AIService
from app.config.settings import settings
from app.core.exceptions import MessageProcessingError
from app.core.logging_config import get_logger

logger = get_logger(__name__)

class MessageService:
    """Service for handling message routing and processing."""

    def __init__(self):
        """Initialize message service."""
        self.ai_service = AIService()
        logger.info("Message service initialized")

    async def handle_message(self, message_request: MessageRequest) -> Optional[MessageResponse]:
        """
        Handle incoming message and route to appropriate processor.
        
        Args:
            message_request: Incoming message to handle
            
        Returns:
            Response message or None if no response needed
            
        Raises:
            MessageProcessingError: If message handling fails
        """
        try:
            logger.info(
                "Handling message",
                user_id=message_request.user_id,
                platform=message_request.platform,
                message_type=message_request.message_type
            )

            # Handle different message types 
            if message_request.message_type == MessageType.COMMAND:
                return await self._handle_command(message_request)
            elif message_request.message_type == MessageType.TEXT:
                return await self._handle_text_message(message_request)
            else:
                logger.warning(
                    "Unknown message type",
                    message_type=message_request.message_type
                )
                return None
        
        except Exception as e:
            logger.error(
                "Failed to handle message",
                user_id=message_request.user_id,
                error=str(e),
                error_type=type(e).__name__
            )
            raise MessageProcessingError(f"Message handling failed: {str(e)}") from e
        
    async def _handle_command(self, message_request: MessageRequest) -> Optional[MessageResponse]:
        """
        Handle command messages.
        
        Args:
            message_request: Command message to handle
            
        Returns:
            Response message for the command
        """
        command = message_request.content.lower().strip()

        if command == f"{settings.command_prefix}dm":
            # Return welcome message for DM command
            return MessageResponse(
                content=settings.welcome_message,
                user_id=message_request.user_id,
                platform=message_request.platform,
                metadata={"command": "dm", "is_welcome": True}
            )
        else:
            logger.info(
                "Unknown command received",
                command=command,
                user_id=message_request.user_id
            )
            return MessageResponse(
                content="Unknown command. Available commands: !dm",
                user_id=message_request.user_id,
                platform=message_request.platform,
                metadata={"command": "unknown"}
            )
        
    async def _handle_text_message(self, message_request: MessageRequest) -> MessageResponse:
        """
        Handle regular text messages through AI service.
        
        Args:
            message_request: Text message to process
            
        Returns:
            AI-generated response message
        """
        return await self.ai_service.process_message(message_request)
    
    def is_command(self, content: str) -> bool:
        """
        Check if message content is a command.
        
        Args:
            content: Message content to check
            
        Returns:
            True if content is a command, False otherwise
        """
        return content.strip().startswith(settings.command_prefix)
    
    async def health_check(self) -> bool:
        """
        Perform health check on message service.
        
        Returns:
            True if service is healthy, False otherwise
        """
        try:
            return await self.ai_service.health_check()
        except Exception as e:
            logger.error("Message service health check failed", error=str(e))
            return False