#!/usr/bin/env python3
"""
Telegram Video Downloader Bot
A bot that downloads videos from YouTube, Instagram, TikTok and other platforms
"""

import logging
import os
import telebot
from bot.handlers import BotHandlers
from config import Config

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

def main():
    """Start the bot."""
    # Create the bot instance
    bot = telebot.TeleBot(Config.BOT_TOKEN)
    
    # Initialize handlers
    bot_handlers = BotHandlers(bot)
    
    # Register command handlers
    bot.message_handler(commands=['start'])(bot_handlers.start_command)
    bot.message_handler(commands=['help'])(bot_handlers.help_command)
    bot.message_handler(commands=['download'])(bot_handlers.download_command)
    bot.message_handler(commands=['mp3'])(bot_handlers.mp3_command)
    bot.message_handler(commands=['admin'])(bot_handlers.admin_command)
    bot.message_handler(commands=['stats'])(bot_handlers.stats_command)
    bot.message_handler(commands=['broadcast'])(bot_handlers.broadcast_command)
    
    # Register callback query handler for inline buttons
    bot.callback_query_handler(func=lambda call: True)(bot_handlers.handle_callback_query)
    
    # Register message handler for URLs
    bot.message_handler(func=lambda message: True)(bot_handlers.handle_url_message)
    
    # Create temp directory if it doesn't exist
    os.makedirs('temp', exist_ok=True)
    
    logger.info("Bot started successfully!")
    
    # Start the bot
    bot.infinity_polling()

if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except Exception as e:
        logger.error(f"Bot failed to start: {e}")
