from pydantic import BaseModel
from typing import Optional, Dict, Any
from datetime import datetime
from enum import Enum

class MessageType(str, Enum):
    """Message type enumeration"""
    TEXT = "text"
    COMMAND = "command"
    SYSTEM = "system"

class Platform(str, Enum):
    """Platform enumeration for future extensions"""
    DISCORD = 'discord'
    TELEGRAM = 'telegram'
    WHATSAPP = 'whatsapp'

class MessageRequest(BaseModel):
    """Incoming message request model."""
    content: str
    user_id: str
    username: str
    platform: Platform
    message_type: MessageType = MessageType.TEXT
    metadata: Optional[Dict[str, Any]] = None

class MessageResponse(BaseModel):
    """Outgoing message response model."""
    content: str
    user_id: str
    platform: Platform
    metadata: Optional[Dict[str, Any]] = None
    timestamp: datetime = datetime.utcnow()

class AIRequest(BaseModel):
    """AI service request model."""
    message: str
    user_id: str
    context: Optional[Dict[str, Any]] = None
    
class AIResponse(BaseModel):
    """AI service response model."""
    response: str
    tokens_used: Optional[int] = None
    model_used: str
    processing_time: Optional[float] = None