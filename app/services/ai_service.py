from typing import Dict, Any
from app.adapters.openai_adapter import OpenAIAdapter
from app.models.message_models import MessageRequest, MessageResponse, AIRequest
from app.core.exceptions import AIServiceError
from app.core.logging_config import get_logger

logger = get_logger(__name__)

class AIService:
    """Service for processing AI conversations."""

    def __init__(self):
        """Initialize AI service with adapters."""
        self.openai_adapter = OpenAIAdapter()
        logger.info("AI service initialized")

    async def process_message(self, message_request: MessageRequest) -> MessageResponse:
        """
        Process incoming message and generate AI response.
        
        Args:
            message_request: Incoming message to process
            
        Returns:
            Response message with AI-generated content
            
        Raises:
            AIServiceError: If message processing fails
        """
         
        try:
            logger.info(
                "Processing message",
                user_id=message_request.user_id,
                platform=message_request.platform,
                message_type=message_request.message_type
            )

            # Create AI Request 
            ai_request = AIRequest(
                message=message_request.content,
                user_id=message_request.user_id,
                context=self._build_context(message_request)
            )

            ai_response = await self.openai_adapter.generate_response(ai_request)

            # Create message response 
            response = MessageResponse(
                content=ai_response.response,
                user_id=message_request.user_id,
                platform=message_request.platform,
                metadata={
                    "tokens_used": ai_response.tokens_used,
                    "model_used": ai_response.model_used,
                    "processing_time": ai_response.processing_time
                }
            )

            logger.info(
                "Message processed successfully",
                user_id=message_request.user_id,
                response_length=len(response.content)
            )
            
            return response
        
        except Exception as e:
            logger.error(
                "Failed to process message",
                user_id=message_request.user_id,
                error=str(e),
                error_type=type(e).__name__
            )
            raise AIServiceError(f"Message processing failed: {str(e)}") from e
    
    def _build_context(self, message_request: MessageRequest) -> Dict[str, Any]:
        """
        Build context for AI request.
        
        Args:
            message_request: Original message request
            
        Returns:
            Context dictionary for AI processing
        """
        return {
            "platform": message_request.platform,
            "username": message_request.username,
            "message_type": message_request.message_type,
            "metadata": message_request.metadata or {}
        }
    
    async def health_check(self) -> bool:
        """
        Perform health check on AI service.
        
        Returns:
            True if service is healthy, False otherwise
        """
        try:
            return await self.openai_adapter.health_check()
        except Exception as e:
            logger.error("AI service health check failed", error=str(e))
            return False
    