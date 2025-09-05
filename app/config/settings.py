from pydantic import Field
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    """Application settings with environment variable support."""

    discord_bot_token: str = Field(..., description="Discord bot token")

    # OpenAI Config 
    openai_api_key: str = Field(..., description="OpenAI API key")
    openai_model: str = Field(default="gpt-3.5-turbo", description="OpenAI model to use")
    openai_max_tokens: int = Field(default=1000, description="Maximum tokens for OpenAI response")

    # Application Configuration
    environment: str = Field(default="development", description="Environment (development/production)")
    log_level: str = Field(default="INFO", description="Logging level")
    api_host: str = Field(default="0.0.0.0", description="FastAPI host")
    api_port: int = Field(default=8000, description="FastAPI port")

    # Bot Configuration
    command_prefix: str = Field(default="!", description="Bot command prefix")
    welcome_message: str = Field(
        default="Hello! I'm your AI assistant. Feel free to chat with me!",
        description="Welcome message for new conversations"
    )

    class Config:
        env_file = '.env'
        env_file_encoding = "utf-8"

# Global Settings Instance 
settings = Settings()