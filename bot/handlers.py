"""
Telegram bot command and message handlers
"""

import logging
import re
import time
import os
import telebot
from telebot import types
from bot.downloader import VideoDownloader
from bot.utils import is_supported_url, get_user_language, cleanup_file, format_file_size
from config import Config

logger = logging.getLogger(__name__)

class BotHandlers:
    """Handles all bot commands and messages"""
    
    def __init__(self, bot):
        self.bot = bot
        self.downloader = VideoDownloader()
        self.stats = {
            'users': set(),
            'videos_downloaded': 0,
            'audio_downloaded': 0,
            'start_time': time.time()
        }
    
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
        self._download_video(message, url, audio_only=False)
    
    def mp3_command(self, message):
        """Handle /mp3 command with URL for audio download"""
        text = message.text.split(' ', 1)
        if len(text) < 2:
            user_lang = get_user_language(message.from_user)
            self.bot.reply_to(message, 
                "Please provide a URL after the command.\nExample: /mp3 https://youtube.com/watch?v=..."
            )
            return
        
        url = text[1]
        self._download_video(message, url, audio_only=True)
    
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
            # Show format selection for the first URL found
            self._show_format_selection(message, urls[0])
        else:
            # Not a URL message, ignore
            pass
    
    def _download_video(self, message, url: str, audio_only: bool = False):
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
            msg_key = 'downloading_audio' if audio_only else 'downloading'
            downloading_msg = self.bot.reply_to(message, Config.MESSAGES[msg_key][user_lang])
            
            # Send typing action
            self.bot.send_chat_action(message.chat.id, 'typing')
            
            # Download video or audio
            content_type = "audio" if audio_only else "video"
            logger.info(f"User {user_id} downloading {content_type}: {url}")
            file_path, title = self.downloader.download_video_sync(url, user_id, audio_only)
            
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
            upload_msg_key = 'uploading_audio' if audio_only else 'uploading'
            self.bot.edit_message_text(
                Config.MESSAGES[upload_msg_key][user_lang],
                message.chat.id,
                downloading_msg.message_id
            )
            
            # Send upload action
            self.bot.send_chat_action(message.chat.id, 'upload_video')
            
            # Send video or audio file
            with open(file_path, 'rb') as media_file:
                if audio_only:
                    self.bot.send_audio(
                        message.chat.id,
                        media_file,
                        caption=f"🎵 {title}",
                        title=title
                    )
                else:
                    self.bot.send_video(
                        message.chat.id,
                        media_file,
                        caption=f"📹 {title}",
                        supports_streaming=True
                    )
            
            # Delete the downloading message and send success message
            self.bot.delete_message(message.chat.id, downloading_msg.message_id)
            success_msg_key = 'success_audio' if audio_only else 'success'
            self.bot.reply_to(message, Config.MESSAGES[success_msg_key][user_lang])
            
            # Update stats
            self.stats['users'].add(user_id)
            if audio_only:
                self.stats['audio_downloaded'] += 1
            else:
                self.stats['videos_downloaded'] += 1
            
            logger.info(f"Successfully sent {content_type} to user {user_id}")
            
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
    
    def _show_format_selection(self, message, url: str):
        """Show format selection keyboard for video URL"""
        user_lang = get_user_language(message.from_user)
        
        # Check if URL is supported
        if not is_supported_url(url):
            self.bot.reply_to(message, Config.MESSAGES['error_invalid_url'][user_lang])
            return
        
        # Create inline keyboard
        keyboard = types.InlineKeyboardMarkup(row_width=2)
        
        # Add buttons for video and audio
        video_btn = types.InlineKeyboardButton(
            "🎬 فيديو" if user_lang == 'ar' else "🎬 Video",
            callback_data=f"video:{url}"
        )
        audio_btn = types.InlineKeyboardButton(
            "🎵 صوت MP3" if user_lang == 'ar' else "🎵 Audio MP3",
            callback_data=f"audio:{url}"
        )
        
        keyboard.add(video_btn, audio_btn)
        
        # Send message with keyboard
        self.bot.reply_to(
            message,
            Config.MESSAGES['choose_format'][user_lang],
            reply_markup=keyboard
        )
    
    def handle_callback_query(self, call):
        """Handle inline keyboard button presses"""
        try:
            # Parse callback data
            data_parts = call.data.split(':', 1)
            if len(data_parts) != 2:
                return
            
            format_type, url = data_parts
            audio_only = format_type == 'audio'
            
            # Answer the callback query
            self.bot.answer_callback_query(call.id)
            
            # Delete the selection message
            self.bot.delete_message(call.message.chat.id, call.message.message_id)
            
            # Start download
            self._download_video(call.message, url, audio_only)
            
        except Exception as e:
            logger.error(f"Error handling callback query: {e}")
            self.bot.answer_callback_query(call.id, "خطأ في المعالجة")
    
    def admin_command(self, message):
        """Handle /admin command for administrators"""
        if message.from_user.id != Config.ADMIN_USER_ID:
            user_lang = get_user_language(message.from_user)
            self.bot.reply_to(message, Config.MESSAGES['not_admin'][user_lang])
            return
        
        user_lang = get_user_language(message.from_user)
        
        # Calculate stats
        total_users = len(self.stats['users'])
        videos = self.stats['videos_downloaded']
        audio = self.stats['audio_downloaded']
        
        admin_text = Config.MESSAGES['admin_panel'][user_lang].format(
            users=total_users,
            videos=videos,
            audio=audio
        )
        
        self.bot.reply_to(message, admin_text)
        logger.info(f"Admin panel accessed by user {message.from_user.id}")
    
    def stats_command(self, message):
        """Handle /stats command for detailed statistics"""
        if message.from_user.id != Config.ADMIN_USER_ID:
            user_lang = get_user_language(message.from_user)
            self.bot.reply_to(message, Config.MESSAGES['not_admin'][user_lang])
            return
        
        user_lang = get_user_language(message.from_user)
        
        # Calculate detailed stats
        total_users = len(self.stats['users'])
        videos = self.stats['videos_downloaded']
        audio = self.stats['audio_downloaded']
        uptime = time.time() - self.stats['start_time']
        uptime_str = f"{uptime/3600:.1f} hours" if uptime > 3600 else f"{uptime/60:.1f} minutes"
        
        # Calculate storage usage
        try:
            temp_size = sum(os.path.getsize(os.path.join(dirpath, filename))
                          for dirpath, dirnames, filenames in os.walk('temp')
                          for filename in filenames)
            storage_str = format_file_size(temp_size)
        except:
            storage_str = "Unknown"
        
        stats_text = Config.MESSAGES['stats'][user_lang].format(
            users=total_users,
            videos=videos,
            audio=audio,
            uptime=uptime_str,
            storage=storage_str
        )
        
        self.bot.reply_to(message, stats_text)
        logger.info(f"Detailed stats accessed by user {message.from_user.id}")
    
    def broadcast_command(self, message):
        """Handle /broadcast command for sending messages to all users"""
        if message.from_user.id != Config.ADMIN_USER_ID:
            user_lang = get_user_language(message.from_user)
            self.bot.reply_to(message, Config.MESSAGES['not_admin'][user_lang])
            return
        
        # Get message text after command
        text_parts = message.text.split(' ', 1)
        if len(text_parts) < 2:
            self.bot.reply_to(message, "يرجى كتابة الرسالة بعد الأمر\nمثال: /broadcast مرحبا بالجميع")
            return
        
        broadcast_text = text_parts[1]
        
        # Send to all users
        sent_count = 0
        failed_count = 0
        
        for user_id in self.stats['users']:
            try:
                self.bot.send_message(user_id, broadcast_text)
                sent_count += 1
            except Exception as e:
                failed_count += 1
                logger.error(f"Failed to send broadcast to user {user_id}: {e}")
        
        # Report results
        result_text = f"📢 تم الإرسال\n✅ نجح: {sent_count}\n❌ فشل: {failed_count}"
        self.bot.reply_to(message, result_text)
        
        logger.info(f"Broadcast sent by admin. Success: {sent_count}, Failed: {failed_count}")
