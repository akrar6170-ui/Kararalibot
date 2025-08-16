"""
Telegram bot command and message handlers
"""

import logging
import re
import telebot
from bot.downloader import VideoDownloader
from bot.utils import is_supported_url, get_user_language, cleanup_file
from config import Config

logger = logging.getLogger(__name__)

class BotHandlers:
    """Handles all bot commands and messages"""
    
    def __init__(self, bot):
        self.bot = bot
        self.downloader = VideoDownloader()
    
    def start_command(self, message):
        """Handle /start command"""
        user_lang = get_user_language(message.from_user)
        text = Config.MESSAGES['start'][user_lang]
        
        self.bot.reply_to(message, text)
        logger.info(f"User {message.from_user.id} started the bot")
    
    def help_command(self, message):
        """Handle /help command"""
        user_lang = get_user_language(message.from_user)
        text = Config.MESSAGES['help'][user_lang]
        
        self.bot.reply_to(message, text)
        logger.info(f"User {message.from_user.id} requested help")
    
    def download_command(self, message):
        """Handle /download command with URL"""
        text = message.text.split(' ', 1)
        if len(text) < 2:
            user_lang = get_user_language(message.from_user)
            self.bot.reply_to(message, 
                "Please provide a URL after the command.\nExample: /download https://youtube.com/watch?v=..."
            )
            return
        
        url = text[1]
        self._download_video(message, url)
    
    def handle_url_message(self, message):
        """Handle direct URL messages"""
        # Skip if it's a command
        if message.text.startswith('/'):
            return
            
        message_text = message.text
        
        # Extract URLs from message
        url_pattern = r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+'
        urls = re.findall(url_pattern, message_text)
        
        if urls:
            # Process the first URL found
            self._download_video(message, urls[0])
        else:
            # Not a URL message, ignore
            pass
    
    def _download_video(self, message, url: str):
        """Download and send video from URL"""
        user_lang = get_user_language(message.from_user)
        user_id = message.from_user.id
        
        # Check if URL is supported
        if not is_supported_url(url):
            self.bot.reply_to(message, Config.MESSAGES['error_invalid_url'][user_lang])
            return
        
        downloading_msg = None
        file_path = None
        try:
            # Send downloading message
            downloading_msg = self.bot.reply_to(message, Config.MESSAGES['downloading'][user_lang])
            
            # Send typing action
            self.bot.send_chat_action(message.chat.id, 'typing')
            
            # Download video
            logger.info(f"User {user_id} downloading video: {url}")
            file_path, title = self.downloader.download_video_sync(url, user_id)
            
            if not file_path:
                self.bot.edit_message_text(
                    Config.MESSAGES['error_download_failed'][user_lang],
                    message.chat.id,
                    downloading_msg.message_id
                )
                return
            
            # Check file size
            import os
            file_size = os.path.getsize(file_path)
            if file_size > Config.MAX_FILE_SIZE:
                cleanup_file(file_path)
                self.bot.edit_message_text(
                    Config.MESSAGES['error_file_too_large'][user_lang],
                    message.chat.id,
                    downloading_msg.message_id
                )
                return
            
            # Send uploading message
            self.bot.edit_message_text(
                Config.MESSAGES['uploading'][user_lang],
                message.chat.id,
                downloading_msg.message_id
            )
            
            # Send upload action
            self.bot.send_chat_action(message.chat.id, 'upload_video')
            
            # Send video file
            with open(file_path, 'rb') as video_file:
                self.bot.send_video(
                    message.chat.id,
                    video_file,
                    caption=f"📹 {title}",
                    supports_streaming=True
                )
            
            # Delete the downloading message and send success message
            self.bot.delete_message(message.chat.id, downloading_msg.message_id)
            self.bot.reply_to(message, Config.MESSAGES['success'][user_lang])
            
            logger.info(f"Successfully sent video to user {user_id}")
            
        except Exception as e:
            logger.error(f"Error downloading video for user {user_id}: {e}")
            try:
                if downloading_msg:
                    self.bot.edit_message_text(
                        Config.MESSAGES['error_upload_failed'][user_lang],
                        message.chat.id,
                        downloading_msg.message_id
                    )
                else:
                    self.bot.reply_to(message, Config.MESSAGES['error_upload_failed'][user_lang])
            except:
                self.bot.reply_to(message, Config.MESSAGES['error_upload_failed'][user_lang])
        
        finally:
            # Cleanup downloaded file
            try:
                if file_path:
                    cleanup_file(file_path)
            except:
                pass
