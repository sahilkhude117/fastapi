class AIServiceError(Exception):
    """Base exception for AI service errors."""
    pass


class OpenAIError(AIServiceError):
    """Exception for OpenAI API errors."""
    pass


class DiscordError(Exception):
    """Base exception for Discord bot errors."""
    pass


class MessageProcessingError(Exception):
    """Exception for message processing errors."""
    pass


class ConfigurationError(Exception):
    """Exception for configuration-related errors."""
    pass