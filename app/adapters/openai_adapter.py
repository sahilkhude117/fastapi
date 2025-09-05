import asyncio
import time
from typing import Optional, Dict, Any
from openai import AsyncOpenAI
from app.config.settings import settings
from app.core.exceptions import OpenAIError
from app.core.logging_config import get_logger
from app.models.message_models import AIRequest, AIResponse

logger = get_logger(__name__)

class OpenAIAdapter:
    """OpenAI API adapter for AI conversation."""

    def __init__(self):
        """Initialize OpenAi client."""
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)
        self.model = settings.openai_model
        self.max_tokens = settings.openai_max_tokens
        logger.info("OpenAI adapter initialized", model=self.model)
    
    async def generate_response(self, request: AIRequest) -> AIResponse:
        """
        Generate AI response for the given request.
        
        Args:
            request: AI request containing message and context
            
        Returns:
            AI response with generated content
            
        Raises:
            OpenAIError: If OpenAI API call fails
        """
        start_time = time.time()

        try:
            logger.info(
                "Generating AI response",
                user_id=request.user_id,
                message_length=len(request.message)
            )

            # Prepare messages for OpenAI 
            messages = [
                {
                    "role": "system",
                    "content": "You are a helpful AI assistant integrated into Discord. Be conversational like you are talking on discord"
                }, {
                    "role": "user",
                    "content": request.message
                }
            ]

            # Make API call 
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=self.max_tokens,
                temperature=0.7
            )

            processing_time = time.time() - start_time

            # Extract response data 
            ai_response = AIResponse(
                response=response.choices[0].message.content,
                tokens_used=response.usage.total_tokens,
                model_used=self.model,
                processing_time=processing_time
            )

            logger.info(
                "AI response generated successfully",
                user_id=request.user_id,
                tokens_used=ai_response.tokens_used,
                processing_time=processing_time
            )

            return ai_response
        
        except Exception as e:
            logger.error(
                "Failed to generate AI response",
                user_id=request.user_id,
                error=str(e),
                error_type=type(e).__name__
            )
            raise OpenAIError(f"OpenAI API error: {str(e)}") from e
        
    async def health_check(self) -> bool:
        """
        Perform health check on OpenAI service.
        
        Returns:
            True if service is healthy, False otherwise
        """
        try:
            test_request = AIRequest(
                message="Hello",
                user_id="health_check"
            )
            await self.generate_response(test_request)
            return True
        except Exception as e:
            logger.error("OpenAI health check failed", error=str(e))
            return False