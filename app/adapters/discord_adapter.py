import asyncio
import discord
from discord.ext import commands
from typing import Optional
from app.config.settings import settings
from app.models.message_models import MessageRequest, MessageResponse, MessageType, Platform
from app.services.message_service import MessageService
from app.core.exceptions import DiscordError
from app.core.logging_config import get_logger

logger = get_logger(__name__)


class DiscordAdapter:
    """Discord bot adapter for handling Discord interactions."""
    
    def __init__(self):
        """Initialize Discord bot."""
        # Configure intents
        intents = discord.Intents.default()
        intents.message_content = True
        intents.dm_messages = True
        
        # Initialize bot
        self.bot = commands.Bot(
            command_prefix=settings.command_prefix,
            intents=intents,
            help_command=None
        )
        
        # Initialize message service
        self.message_service = MessageService()
        
        # Register event handlers
        self._register_events()
        self._register_commands()
        
        logger.info("Discord adapter initialized")
    
    def _register_events(self):
        """Register Discord event handlers."""
        
        @self.bot.event
        async def on_ready():
            logger.info(
                "Discord bot connected",
                bot_name=self.bot.user.name,
                guild_count=len(self.bot.guilds)
            )
        
        @self.bot.event
        async def on_message(message):
            # Ignore bot's own messages
            if message.author == self.bot.user:
                return
            
            try:
                await self._handle_message(message)
            except Exception as e:
                logger.error(
                    "Error handling Discord message",
                    user_id=str(message.author.id),
                    error=str(e),
                    error_type=type(e).__name__
                )
                await message.channel.send("Sorry, I encountered an error processing your message.")
        
        @self.bot.event
        async def on_command_error(ctx, error):
            """Handle command errors silently."""
            if isinstance(error, commands.CommandNotFound):
                # Ignore unknown commands silently
                return
            
            logger.error(
                "Discord command error",
                command=ctx.command.name if ctx.command else "unknown",
                error=str(error),
                error_type=type(error).__name__
            )
    
    def _register_commands(self):
        """Register Discord slash commands."""
        
        @self.bot.command(name='dm')
        async def dm_command(ctx):
            """Send a direct message to the user."""
            try:
                # Create message request for DM command
                message_request = MessageRequest(
                    content=f"{settings.command_prefix}dm",
                    user_id=str(ctx.author.id),
                    username=ctx.author.display_name,
                    platform=Platform.DISCORD,
                    message_type=MessageType.COMMAND,
                    metadata={
                        "guild_id": str(ctx.guild.id) if ctx.guild else None,
                        "channel_id": str(ctx.channel.id)
                    }
                )
                
                # Process through message service
                response = await self.message_service.handle_message(message_request)
                
                if response:
                    # Send DM to user
                    await ctx.author.send(response.content)
                    await ctx.send("I've sent you a direct message!")
                
            except Exception as e:
                logger.error(
                    "Error in DM command",
                    user_id=str(ctx.author.id),
                    error=str(e)
                )
                await ctx.send("Sorry, I couldn't send you a DM. Please check your privacy settings.")
    
    async def _handle_message(self, message):
        """
        Handle incoming Discord message.
        
        Args:
            message: Discord message object
        """
        # Skip if it's a command (will be handled by command processor)
        if message.content.startswith(settings.command_prefix):
            await self.bot.process_commands(message)
            return
        
        # Only respond to DMs or mentions
        if not isinstance(message.channel, discord.DMChannel) and not self.bot.user.mentioned_in(message):
            return
        
        # Clean mention from message content
        content = message.content
        if self.bot.user.mentioned_in(message):
            content = message.content.replace(f'<@{self.bot.user.id}>', '').strip()
        
        # Create message request
        message_request = MessageRequest(
            content=content,
            user_id=str(message.author.id),
            username=message.author.display_name,
            platform=Platform.DISCORD,
            message_type=MessageType.TEXT,
            metadata={
                "guild_id": str(message.guild.id) if message.guild else None,
                "channel_id": str(message.channel.id),
                "is_dm": isinstance(message.channel, discord.DMChannel)
            }
        )
        
        # Process message
        response = await self.message_service.handle_message(message_request)
        
        if response:
            # Send response
            await message.channel.send(response.content)
            
            logger.info(
                "Response sent to Discord",
                user_id=response.user_id,
                response_length=len(response.content)
            )
    
    async def start(self):
        """Start the Discord bot."""
        try:
            logger.info("Starting Discord bot")
            await self.bot.start(settings.discord_bot_token)
        except Exception as e:
            logger.error("Failed to start Discord bot", error=str(e))
            raise DiscordError(f"Discord bot startup failed: {str(e)}") from e
    
    async def stop(self):
        """Stop the Discord bot."""
        try:
            logger.info("Stopping Discord bot")
            await self.bot.close()
        except Exception as e:
            logger.error("Error stopping Discord bot", error=str(e))
    
    async def health_check(self) -> bool:
        """
        Perform health check on Discord bot.
        
        Returns:
            True if bot is connected and healthy, False otherwise
        """
        try:
            return self.bot.is_ready() and not self.bot.is_closed()
        except Exception as e:
            logger.error("Discord health check failed", error=str(e))
            return False