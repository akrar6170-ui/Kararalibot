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
from bot.settings import bot_settings
from config import Config
from datetime import datetime, timedelta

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
            'start_time': time.time(),
            'daily_users': {},
            'weekly_new_users': set()
        }
        self.waiting_for_broadcast = {}
        self.subscribed_users = set()
        self.waiting_for_channel_change = {}
        self.waiting_for_message_edit = {}
        # Use dynamic settings
        self.bot_settings = bot_settings
        # Anti-spam protection
        self.last_processed = {}  # Track last processed message/callback time
    
    def start_command(self, message):
        """Handle /start command"""
        user_id = message.from_user.id
        user_lang = get_user_language(message.from_user)
        
        # Anti-spam protection
        current_time = time.time()
        last_time = self.last_processed.get(f"start_{user_id}", 0)
        if current_time - last_time < 2:  # Prevent duplicate starts within 2 seconds
            return
        self.last_processed[f"start_{user_id}"] = current_time
        
        # Check maintenance mode
        if self.bot_settings.get('maintenance_mode', False) and user_id != Config.ADMIN_USER_ID:
            self.bot.reply_to(message, Config.MESSAGES['maintenance_enabled'][user_lang])
            return
        
        # Check channel subscription first
        if self.bot_settings.get('subscription_required', True) and not self._check_user_subscription(user_id):
            self._show_subscription_required(message)
            return
        
        # Add user to stats
        self.stats['users'].add(user_id)
        today = datetime.now().strftime('%Y-%m-%d')
        if today not in self.stats['daily_users']:
            self.stats['daily_users'][today] = set()
        self.stats['daily_users'][today].add(user_id)
        
        text = Config.MESSAGES['start'][user_lang]
        self.bot.reply_to(message, text)
        logger.info(f"User {user_id} started the bot")
    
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
        """Handle direct URL messages and other text"""
        user_id = message.from_user.id
        
        logger.info(f"Processing message from user {user_id}: {message.text[:50] if message.text else 'No text'}...")
        
        # Check for admin waiting states
        if user_id == Config.ADMIN_USER_ID:
            # Check for broadcast reply
            if user_id in self.waiting_for_broadcast:
                logger.info(f"Admin {user_id} in broadcast mode")
                self._process_broadcast(message)
                return
            # Check for channel change reply
            if user_id in self.waiting_for_channel_change:
                logger.info(f"Admin {user_id} changing channel")
                self._process_channel_change(message)
                return
            # Check for message edit reply
            if user_id in self.waiting_for_message_edit:
                logger.info(f"Admin {user_id} editing message")
                self._process_message_edit(message)
                return
        
        # Check maintenance mode
        if self.bot_settings.get('maintenance_mode', False) and user_id != Config.ADMIN_USER_ID:
            logger.info(f"User {user_id} blocked by maintenance mode")
            user_lang = get_user_language(message.from_user)
            self.bot.reply_to(message, Config.MESSAGES['maintenance_enabled'][user_lang])
            return
        
        # Skip if it's a command
        if message.text and message.text.startswith('/'):
            logger.info(f"Skipping command message from user {user_id}")
            return
        
        # Check channel subscription
        subscription_required = self.bot_settings.get('subscription_required', True)
        is_subscribed = self._check_user_subscription(user_id)
        logger.info(f"User {user_id}: subscription_required={subscription_required}, is_subscribed={is_subscribed}")
        
        if subscription_required and not is_subscribed:
            logger.info(f"User {user_id} not subscribed, showing subscription message")
            self._show_subscription_required(message)
            return
            
        message_text = message.text or ""
        
        # Extract URLs from message - improved pattern
        url_pattern = r'https?://[^\s]+'
        urls = re.findall(url_pattern, message_text)
        logger.info(f"Found {len(urls)} URLs in message: {urls}")
        
        if urls:
            url = urls[0]
            if is_supported_url(url):
                logger.info(f"Processing supported URL: {url}")
                # Show format selection for the first URL found
                self._show_format_selection(message, url)
            else:
                logger.info(f"Unsupported URL: {url}")
                user_lang = get_user_language(message.from_user)
                self.bot.reply_to(message, Config.MESSAGES['error_invalid_url'][user_lang])
        else:
            # Not a URL message, ignore
            logger.info(f"No URLs found in message from user {user_id}")
            pass
    
    def _download_video(self, message, url: str, audio_only: bool = False):
        """Download and send video from URL"""
        user_lang = get_user_language(message.from_user)
        user_id = message.from_user.id
        
        # Check channel subscription
        if not self._check_user_subscription(user_id):
            self._show_subscription_required(message)
            return
        
        # Check if URL is supported
        if not is_supported_url(url):
            self.bot.reply_to(message, Config.MESSAGES['error_invalid_url'][user_lang])
            return
        
        downloading_msg = None
        file_path = None
        try:
            # Send downloading message - use send_message instead of reply_to to avoid issues
            msg_key = 'downloading_audio' if audio_only else 'downloading'
            downloading_msg = self.bot.send_message(message.chat.id, Config.MESSAGES[msg_key][user_lang])
            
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
            try:
                self.bot.delete_message(message.chat.id, downloading_msg.message_id)
            except:
                pass
            success_msg_key = 'success_audio' if audio_only else 'success'
            self.bot.send_message(message.chat.id, Config.MESSAGES[success_msg_key][user_lang])
            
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
                    self.bot.send_message(message.chat.id, Config.MESSAGES['error_upload_failed'][user_lang])
            except:
                self.bot.send_message(message.chat.id, Config.MESSAGES['error_upload_failed'][user_lang])
        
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
        
        # Check channel subscription
        if not self._check_user_subscription(message.from_user.id):
            self._show_subscription_required(message)
            return
        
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
            user_id = call.from_user.id
            user_lang = get_user_language(call.from_user)
            
            # Anti-spam protection
            current_time = time.time()
            last_time = self.last_processed.get(f"callback_{user_id}_{call.data}", 0)
            if current_time - last_time < 1:  # Prevent duplicate calls within 1 second
                self.bot.answer_callback_query(call.id)
                return
            self.last_processed[f"callback_{user_id}_{call.data}"] = current_time
            
            # Handle different callback types
            if call.data.startswith('video:') or call.data.startswith('audio:'):
                self._handle_download_callback(call)
            elif call.data == 'check_subscription':
                self._handle_subscription_check(call)
            elif call.data.startswith('admin_'):
                self._handle_admin_callback(call)
            elif call.data.startswith('bot_'):
                self._handle_bot_control_callback(call)
            elif call.data.startswith('sub_'):
                self._handle_subscription_callback(call)
            elif call.data.startswith('msg_'):
                self._handle_message_edit_callback(call)
            elif call.data.startswith('channel_'):
                self._handle_channel_callback(call)
            else:
                logger.warning(f"Unknown callback data: {call.data}")
                self.bot.answer_callback_query(call.id, "أمر غير معروف")
                
        except Exception as e:
            logger.error(f"Error handling callback query: {e}")
            try:
                self.bot.answer_callback_query(call.id, "خطأ في المعالجة")
            except:
                pass
    
    def admin_command(self, message):
        """Handle /admin command for administrators"""
        if message.from_user.id != Config.ADMIN_USER_ID:
            user_lang = get_user_language(message.from_user)
            self.bot.reply_to(message, Config.MESSAGES['not_admin'][user_lang])
            return
        
        self._show_admin_panel(message)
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
        self._send_broadcast(message, broadcast_text)
    
    def _check_user_subscription(self, user_id: int) -> bool:
        """Check if user is subscribed to required channel"""
        try:
            if user_id in self.subscribed_users:
                return True
                
            if user_id == Config.ADMIN_USER_ID:
                self.subscribed_users.add(user_id)
                return True
            
            # Check with Telegram API
            required_channel = self.bot_settings.get('required_channel', Config.REQUIRED_CHANNEL)
            try:
                member = self.bot.get_chat_member(required_channel, user_id)
                if member.status in ['member', 'administrator', 'creator']:
                    self.subscribed_users.add(user_id)
                    return True
            except Exception as e:
                logger.error(f"Error checking subscription for {user_id}: {e}")
                # If channel doesn't exist or API error, disable subscription check temporarily
                if "chat not found" in str(e).lower():
                    logger.warning(f"Channel {required_channel} not found, allowing access")
                    return True
                # For other errors, allow access to avoid blocking users
                return True
                
            return False
        except:
            # If anything fails, allow access
            return True
    
    def _show_subscription_required(self, message):
        """Show subscription required message"""
        user_lang = get_user_language(message.from_user)
        
        keyboard = types.InlineKeyboardMarkup(row_width=1)
        
        # Join channel button
        required_channel = self.bot_settings.get('required_channel', Config.REQUIRED_CHANNEL)
        join_btn = types.InlineKeyboardButton(
            Config.MESSAGES['join_channel'][user_lang],
            url=f"https://t.me/{required_channel.replace('@', '')}"
        )
        
        # Check subscription button
        check_btn = types.InlineKeyboardButton(
            Config.MESSAGES['check_subscription'][user_lang],
            callback_data='check_subscription'
        )
        
        keyboard.add(join_btn)
        keyboard.add(check_btn)
        
        required_channel = self.bot_settings.get('required_channel', Config.REQUIRED_CHANNEL)
        text = Config.MESSAGES['channel_subscription_required'][user_lang].format(
            channel=required_channel
        )
        
        self.bot.reply_to(message, text, reply_markup=keyboard)
    
    def _handle_subscription_check(self, call):
        """Handle subscription check callback"""
        user_id = call.from_user.id
        user_lang = get_user_language(call.from_user)
        
        if self._check_user_subscription(user_id):
            self.bot.answer_callback_query(call.id, Config.MESSAGES['subscription_confirmed'][user_lang])
            # Delete the subscription message
            try:
                self.bot.delete_message(call.message.chat.id, call.message.message_id)
            except:
                pass
            # Show start message
            text = Config.MESSAGES['start'][user_lang]
            self.bot.send_message(call.message.chat.id, text)
        else:
            self.bot.answer_callback_query(call.id, Config.MESSAGES['subscription_failed'][user_lang])
    
    def _show_admin_panel(self, message):
        """Show interactive admin panel"""
        user_lang = get_user_language(message.from_user)
        
        keyboard = types.InlineKeyboardMarkup(row_width=2)
        
        # Create admin buttons
        stats_btn = types.InlineKeyboardButton(
            Config.MESSAGES['admin_stats_btn'][user_lang],
            callback_data='admin_stats'
        )
        broadcast_btn = types.InlineKeyboardButton(
            Config.MESSAGES['admin_broadcast_btn'][user_lang],
            callback_data='admin_broadcast'
        )
        users_btn = types.InlineKeyboardButton(
            Config.MESSAGES['admin_users_btn'][user_lang],
            callback_data='admin_users'
        )
        settings_btn = types.InlineKeyboardButton(
            Config.MESSAGES['admin_settings_btn'][user_lang],
            callback_data='admin_settings'
        )
        close_btn = types.InlineKeyboardButton(
            Config.MESSAGES['admin_close_btn'][user_lang],
            callback_data='admin_close'
        )
        
        # Add new advanced buttons
        bot_control_btn = types.InlineKeyboardButton(
            Config.MESSAGES['admin_bot_control_btn'][user_lang],
            callback_data='admin_bot_control'
        )
        subscription_btn = types.InlineKeyboardButton(
            Config.MESSAGES['admin_subscription_btn'][user_lang],
            callback_data='admin_subscription'
        )
        messages_btn = types.InlineKeyboardButton(
            Config.MESSAGES['admin_messages_btn'][user_lang],
            callback_data='admin_messages'
        )
        channels_btn = types.InlineKeyboardButton(
            Config.MESSAGES['admin_channels_btn'][user_lang],
            callback_data='admin_channels'
        )
        
        keyboard.add(stats_btn, broadcast_btn)
        keyboard.add(users_btn, bot_control_btn)
        keyboard.add(subscription_btn, messages_btn)
        keyboard.add(channels_btn, settings_btn)
        keyboard.add(close_btn)
        
        text = Config.MESSAGES['admin_panel_interactive'][user_lang]
        self.bot.reply_to(message, text, reply_markup=keyboard)
    
    def _handle_admin_callback(self, call):
        """Handle admin panel callbacks"""
        if call.from_user.id != Config.ADMIN_USER_ID:
            self.bot.answer_callback_query(call.id, "غير مصرح")
            return
        
        user_lang = get_user_language(call.from_user)
        
        if call.data == 'admin_stats':
            self._show_admin_stats(call)
        elif call.data == 'admin_broadcast':
            self._start_broadcast(call)
        elif call.data == 'admin_users':
            self._show_user_management(call)
        elif call.data == 'admin_settings':
            self._show_settings(call)
        elif call.data == 'admin_bot_control':
            self._show_bot_control(call)
        elif call.data == 'admin_subscription':
            self._show_subscription_management(call)
        elif call.data == 'admin_messages':
            self._show_message_editor(call)
        elif call.data == 'admin_channels':
            self._show_channel_settings(call)
        elif call.data.startswith('bot_'):
            self._handle_bot_control_callback(call)
        elif call.data.startswith('sub_'):
            self._handle_subscription_callback(call)
        elif call.data.startswith('msg_'):
            self._handle_message_edit_callback(call)
        elif call.data.startswith('channel_'):
            self._handle_channel_callback(call)
        elif call.data == 'admin_close':
            try:
                self.bot.delete_message(call.message.chat.id, call.message.message_id)
            except:
                pass
            self.bot.answer_callback_query(call.id, "تم الإغلاق")
        elif call.data == 'admin_back':
            self._edit_to_admin_panel(call)
    
    def _show_admin_stats(self, call):
        """Show detailed statistics"""
        user_lang = get_user_language(call.from_user)
        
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
        
        # Add back button
        keyboard = types.InlineKeyboardMarkup()
        back_btn = types.InlineKeyboardButton(
            Config.MESSAGES['admin_back_btn'][user_lang],
            callback_data='admin_back'
        )
        keyboard.add(back_btn)
        
        try:
            self.bot.edit_message_text(
                stats_text,
                call.message.chat.id,
                call.message.message_id,
                reply_markup=keyboard
            )
        except:
            self.bot.send_message(call.message.chat.id, stats_text, reply_markup=keyboard)
        
        self.bot.answer_callback_query(call.id)
    
    def _start_broadcast(self, call):
        """Start broadcast process"""
        user_lang = get_user_language(call.from_user)
        
        # Mark user as waiting for broadcast
        self.waiting_for_broadcast[call.from_user.id] = True
        
        # Show broadcast prompt with back button
        keyboard = types.InlineKeyboardMarkup()
        back_btn = types.InlineKeyboardButton(
            Config.MESSAGES['admin_back_btn'][user_lang],
            callback_data='admin_back'
        )
        keyboard.add(back_btn)
        
        try:
            self.bot.edit_message_text(
                Config.MESSAGES['broadcast_prompt'][user_lang],
                call.message.chat.id,
                call.message.message_id,
                reply_markup=keyboard
            )
        except:
            self.bot.send_message(call.message.chat.id, Config.MESSAGES['broadcast_prompt'][user_lang], reply_markup=keyboard)
        
        self.bot.answer_callback_query(call.id)
    
    def _show_user_management(self, call):
        """Show user management panel"""
        user_lang = get_user_language(call.from_user)
        
        total_users = len(self.stats['users'])
        today = datetime.now().strftime('%Y-%m-%d')
        active_today = len(self.stats['daily_users'].get(today, set()))
        new_users_7days = len(self.stats['weekly_new_users'])
        
        text = Config.MESSAGES['user_management'][user_lang].format(
            total=total_users,
            active=active_today,
            new=new_users_7days
        )
        
        keyboard = types.InlineKeyboardMarkup()
        back_btn = types.InlineKeyboardButton(
            Config.MESSAGES['admin_back_btn'][user_lang],
            callback_data='admin_back'
        )
        keyboard.add(back_btn)
        
        try:
            self.bot.edit_message_text(
                text,
                call.message.chat.id,
                call.message.message_id,
                reply_markup=keyboard
            )
        except:
            self.bot.send_message(call.message.chat.id, text, reply_markup=keyboard)
        
        self.bot.answer_callback_query(call.id)
    
    def _show_settings(self, call):
        """Show bot settings"""
        user_lang = get_user_language(call.from_user)
        
        max_size = format_file_size(Config.MAX_FILE_SIZE)
        
        text = Config.MESSAGES['settings_panel'][user_lang].format(
            channel=Config.REQUIRED_CHANNEL,
            max_size=max_size,
            admin_id=Config.ADMIN_USER_ID
        )
        
        keyboard = types.InlineKeyboardMarkup()
        back_btn = types.InlineKeyboardButton(
            Config.MESSAGES['admin_back_btn'][user_lang],
            callback_data='admin_back'
        )
        keyboard.add(back_btn)
        
        try:
            self.bot.edit_message_text(
                text,
                call.message.chat.id,
                call.message.message_id,
                reply_markup=keyboard
            )
        except:
            self.bot.send_message(call.message.chat.id, text, reply_markup=keyboard)
        
        self.bot.answer_callback_query(call.id)
    
    def _edit_to_admin_panel(self, call):
        """Edit message back to admin panel"""
        user_lang = get_user_language(call.from_user)
        
        # Remove from broadcast waiting if exists
        if call.from_user.id in self.waiting_for_broadcast:
            del self.waiting_for_broadcast[call.from_user.id]
        
        keyboard = types.InlineKeyboardMarkup(row_width=2)
        
        # Create admin buttons
        stats_btn = types.InlineKeyboardButton(
            Config.MESSAGES['admin_stats_btn'][user_lang],
            callback_data='admin_stats'
        )
        broadcast_btn = types.InlineKeyboardButton(
            Config.MESSAGES['admin_broadcast_btn'][user_lang],
            callback_data='admin_broadcast'
        )
        users_btn = types.InlineKeyboardButton(
            Config.MESSAGES['admin_users_btn'][user_lang],
            callback_data='admin_users'
        )
        settings_btn = types.InlineKeyboardButton(
            Config.MESSAGES['admin_settings_btn'][user_lang],
            callback_data='admin_settings'
        )
        close_btn = types.InlineKeyboardButton(
            Config.MESSAGES['admin_close_btn'][user_lang],
            callback_data='admin_close'
        )
        
        # Add new advanced buttons
        bot_control_btn = types.InlineKeyboardButton(
            Config.MESSAGES['admin_bot_control_btn'][user_lang],
            callback_data='admin_bot_control'
        )
        subscription_btn = types.InlineKeyboardButton(
            Config.MESSAGES['admin_subscription_btn'][user_lang],
            callback_data='admin_subscription'
        )
        messages_btn = types.InlineKeyboardButton(
            Config.MESSAGES['admin_messages_btn'][user_lang],
            callback_data='admin_messages'
        )
        channels_btn = types.InlineKeyboardButton(
            Config.MESSAGES['admin_channels_btn'][user_lang],
            callback_data='admin_channels'
        )
        
        keyboard.add(stats_btn, broadcast_btn)
        keyboard.add(users_btn, bot_control_btn)
        keyboard.add(subscription_btn, messages_btn)
        keyboard.add(channels_btn, settings_btn)
        keyboard.add(close_btn)
        
        text = Config.MESSAGES['admin_panel_interactive'][user_lang]
        
        try:
            self.bot.edit_message_text(
                text,
                call.message.chat.id,
                call.message.message_id,
                reply_markup=keyboard
            )
        except:
            self.bot.send_message(call.message.chat.id, text, reply_markup=keyboard)
        
        self.bot.answer_callback_query(call.id)
    
    def _handle_download_callback(self, call):
        """Handle download format selection callback"""
        try:
            # Parse callback data
            data_parts = call.data.split(':', 1)
            if len(data_parts) != 2:
                return
            
            format_type, url = data_parts
            audio_only = format_type == 'audio'
            
            # Answer the callback query
            self.bot.answer_callback_query(call.id)
            
            # Create a new message object for download instead of using the callback message
            import types as python_types
            
            # Create a mock message object that won't cause issues
            mock_message = python_types.SimpleNamespace()
            mock_message.chat = call.message.chat
            mock_message.from_user = call.from_user
            mock_message.message_id = call.message.message_id
            
            # Delete the selection message
            try:
                self.bot.delete_message(call.message.chat.id, call.message.message_id)
            except:
                pass
            
            # Start download with mock message
            self._download_video(mock_message, url, audio_only)
            
        except Exception as e:
            logger.error(f"Error handling download callback: {e}")
    
    def _process_broadcast(self, message):
        """Process broadcast message"""
        user_id = message.from_user.id
        broadcast_text = message.text
        
        # Remove from waiting list
        if user_id in self.waiting_for_broadcast:
            del self.waiting_for_broadcast[user_id]
        
        self._send_broadcast(message, broadcast_text)
    
    def _send_broadcast(self, message, broadcast_text):
        """Send broadcast to all users"""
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
    
    def _process_channel_change(self, message):
        """Process channel change from admin"""
        user_id = message.from_user.id
        new_channel = message.text.strip()
        
        # Remove from waiting list
        if user_id in self.waiting_for_channel_change:
            del self.waiting_for_channel_change[user_id]
        
        # Validate channel format
        if not (new_channel.startswith('@') or new_channel.startswith('-100')):
            self.bot.reply_to(message, "❌ تنسيق القناة غير صحيح. استخدم @channelname أو -100XXXXXXXXX")
            return
        
        # Update channel in dynamic settings
        self.bot_settings.update_channel(new_channel)
        user_lang = get_user_language(message.from_user)
        success_text = Config.MESSAGES['channel_updated'][user_lang].format(channel=new_channel)
        self.bot.reply_to(message, success_text)
        
        logger.info(f"Admin updated required channel to: {new_channel}")
    
    def _process_message_edit(self, message):
        """Process message edit from admin"""
        user_id = message.from_user.id
        new_message = message.text
        
        # Get message type from waiting dict
        if user_id not in self.waiting_for_message_edit:
            return
        
        message_type = self.waiting_for_message_edit[user_id]
        del self.waiting_for_message_edit[user_id]
        
        # Update message in config
        user_lang = get_user_language(message.from_user)
        if message_type in Config.MESSAGES:
            Config.MESSAGES[message_type][user_lang] = new_message
            self.bot.reply_to(message, Config.MESSAGES['message_updated'][user_lang])
            logger.info(f"Admin updated {message_type} message")
        else:
            self.bot.reply_to(message, "❌ نوع الرسالة غير صحيح")
    
    def _show_bot_control(self, call):
        """Show bot control panel"""
        user_lang = get_user_language(call.from_user)
        
        # Get current status
        status = Config.MESSAGES['maintenance'][user_lang] if self.bot_settings.get('maintenance_mode', False) else Config.MESSAGES['online'][user_lang]
        total_downloads = self.stats['videos_downloaded'] + self.stats['audio_downloaded']
        active_users = len(self.stats['users'])
        
        text = Config.MESSAGES['bot_control_panel'][user_lang].format(
            status=status,
            active_users=active_users,
            total_downloads=total_downloads
        )
        
        keyboard = types.InlineKeyboardMarkup(row_width=2)
        
        # Bot control buttons
        restart_btn = types.InlineKeyboardButton(
            Config.MESSAGES['bot_restart_btn'][user_lang],
            callback_data='bot_restart'
        )
        maintenance_btn = types.InlineKeyboardButton(
            Config.MESSAGES['bot_maintenance_btn'][user_lang],
            callback_data='bot_maintenance'
        )
        cache_btn = types.InlineKeyboardButton(
            Config.MESSAGES['clear_cache_btn'][user_lang],
            callback_data='bot_clear_cache'
        )
        back_btn = types.InlineKeyboardButton(
            Config.MESSAGES['admin_back_btn'][user_lang],
            callback_data='admin_back'
        )
        
        keyboard.add(restart_btn, maintenance_btn)
        keyboard.add(cache_btn)
        keyboard.add(back_btn)
        
        try:
            self.bot.edit_message_text(
                text,
                call.message.chat.id,
                call.message.message_id,
                reply_markup=keyboard
            )
        except:
            self.bot.send_message(call.message.chat.id, text, reply_markup=keyboard)
        
        self.bot.answer_callback_query(call.id)
    
    def _show_subscription_management(self, call):
        """Show subscription management panel"""
        user_lang = get_user_language(call.from_user)
        
        subscribed_count = len(self.subscribed_users)
        bypass_status = Config.MESSAGES['disabled'][user_lang] if self.bot_settings.get('subscription_required', True) else Config.MESSAGES['enabled'][user_lang]
        
        text = Config.MESSAGES['subscription_management'][user_lang].format(
            channel=self.bot_settings.get('required_channel', Config.REQUIRED_CHANNEL),
            subscribed=subscribed_count,
            bypass=bypass_status
        )
        
        keyboard = types.InlineKeyboardMarkup(row_width=2)
        
        change_channel_btn = types.InlineKeyboardButton(
            Config.MESSAGES['change_channel_btn'][user_lang],
            callback_data='sub_change_channel'
        )
        toggle_sub_btn = types.InlineKeyboardButton(
            Config.MESSAGES['toggle_subscription_btn'][user_lang],
            callback_data='sub_toggle'
        )
        check_users_btn = types.InlineKeyboardButton(
            Config.MESSAGES['check_all_users_btn'][user_lang],
            callback_data='sub_check_all'
        )
        back_btn = types.InlineKeyboardButton(
            Config.MESSAGES['admin_back_btn'][user_lang],
            callback_data='admin_back'
        )
        
        keyboard.add(change_channel_btn, toggle_sub_btn)
        keyboard.add(check_users_btn)
        keyboard.add(back_btn)
        
        try:
            self.bot.edit_message_text(
                text,
                call.message.chat.id,
                call.message.message_id,
                reply_markup=keyboard
            )
        except:
            self.bot.send_message(call.message.chat.id, text, reply_markup=keyboard)
        
        self.bot.answer_callback_query(call.id)
    
    def _show_message_editor(self, call):
        """Show message editor panel"""
        user_lang = get_user_language(call.from_user)
        
        text = Config.MESSAGES['message_editor'][user_lang]
        
        keyboard = types.InlineKeyboardMarkup(row_width=2)
        
        start_msg_btn = types.InlineKeyboardButton(
            Config.MESSAGES['edit_start_msg_btn'][user_lang],
            callback_data='msg_edit_start'
        )
        help_msg_btn = types.InlineKeyboardButton(
            Config.MESSAGES['edit_help_msg_btn'][user_lang],
            callback_data='msg_edit_help'
        )
        error_msg_btn = types.InlineKeyboardButton(
            Config.MESSAGES['edit_error_msg_btn'][user_lang],
            callback_data='msg_edit_error'
        )
        sub_msg_btn = types.InlineKeyboardButton(
            Config.MESSAGES['edit_subscription_msg_btn'][user_lang],
            callback_data='msg_edit_subscription'
        )
        back_btn = types.InlineKeyboardButton(
            Config.MESSAGES['admin_back_btn'][user_lang],
            callback_data='admin_back'
        )
        
        keyboard.add(start_msg_btn, help_msg_btn)
        keyboard.add(error_msg_btn, sub_msg_btn)
        keyboard.add(back_btn)
        
        try:
            self.bot.edit_message_text(
                text,
                call.message.chat.id,
                call.message.message_id,
                reply_markup=keyboard
            )
        except:
            self.bot.send_message(call.message.chat.id, text, reply_markup=keyboard)
        
        self.bot.answer_callback_query(call.id)
    
    def _show_channel_settings(self, call):
        """Show channel settings panel"""
        user_lang = get_user_language(call.from_user)
        
        check_enabled = Config.MESSAGES['yes'][user_lang] if self.bot_settings.get('subscription_required', True) else Config.MESSAGES['no'][user_lang]
        
        text = Config.MESSAGES['channel_settings'][user_lang].format(
            channel=self.bot_settings.get('required_channel', Config.REQUIRED_CHANNEL),
            name=self.bot_settings.get('required_channel_name', Config.REQUIRED_CHANNEL_NAME),
            check_enabled=check_enabled
        )
        
        keyboard = types.InlineKeyboardMarkup(row_width=2)
        
        update_btn = types.InlineKeyboardButton(
            Config.MESSAGES['update_channel_btn'][user_lang],
            callback_data='channel_update'
        )
        test_btn = types.InlineKeyboardButton(
            Config.MESSAGES['test_channel_btn'][user_lang],
            callback_data='channel_test'
        )
        members_btn = types.InlineKeyboardButton(
            Config.MESSAGES['view_members_btn'][user_lang],
            callback_data='channel_members'
        )
        back_btn = types.InlineKeyboardButton(
            Config.MESSAGES['admin_back_btn'][user_lang],
            callback_data='admin_back'
        )
        
        keyboard.add(update_btn, test_btn)
        keyboard.add(members_btn)
        keyboard.add(back_btn)
        
        try:
            self.bot.edit_message_text(
                text,
                call.message.chat.id,
                call.message.message_id,
                reply_markup=keyboard
            )
        except:
            self.bot.send_message(call.message.chat.id, text, reply_markup=keyboard)
        
        self.bot.answer_callback_query(call.id)
    
    def _handle_bot_control_callback(self, call):
        """Handle bot control callbacks"""
        user_lang = get_user_language(call.from_user)
        
        if call.data == 'bot_restart':
            self.bot.answer_callback_query(call.id, Config.MESSAGES['bot_restarted'][user_lang])
            # Note: Actual restart would require external process management
        elif call.data == 'bot_maintenance':
            new_mode = self.bot_settings.toggle_maintenance()
            if new_mode:
                message = Config.MESSAGES['maintenance_enabled'][user_lang]
            else:
                message = Config.MESSAGES['maintenance_disabled'][user_lang]
            self.bot.answer_callback_query(call.id, message)
            self._show_bot_control(call)  # Refresh the panel
        elif call.data == 'bot_clear_cache':
            # Clear temp files
            import shutil
            try:
                if os.path.exists('temp'):
                    shutil.rmtree('temp')
                    os.makedirs('temp', exist_ok=True)
                self.bot.answer_callback_query(call.id, Config.MESSAGES['cache_cleared'][user_lang])
            except Exception as e:
                self.bot.answer_callback_query(call.id, f"خطأ في مسح التخزين: {str(e)}")
    
    def _handle_subscription_callback(self, call):
        """Handle subscription management callbacks"""
        user_lang = get_user_language(call.from_user)
        
        if call.data == 'sub_change_channel':
            self.waiting_for_channel_change[call.from_user.id] = True
            keyboard = types.InlineKeyboardMarkup()
            back_btn = types.InlineKeyboardButton(
                Config.MESSAGES['admin_back_btn'][user_lang],
                callback_data='admin_back'
            )
            keyboard.add(back_btn)
            
            try:
                self.bot.edit_message_text(
                    Config.MESSAGES['change_channel_prompt'][user_lang],
                    call.message.chat.id,
                    call.message.message_id,
                    reply_markup=keyboard
                )
            except:
                self.bot.send_message(call.message.chat.id, Config.MESSAGES['change_channel_prompt'][user_lang], reply_markup=keyboard)
            
            self.bot.answer_callback_query(call.id)
        elif call.data == 'sub_toggle':
            new_status = self.bot_settings.toggle_subscription_required()
            status = Config.MESSAGES['enabled'][user_lang] if new_status else Config.MESSAGES['disabled'][user_lang]
            message = Config.MESSAGES['subscription_toggled'][user_lang].format(status=status)
            self.bot.answer_callback_query(call.id, message)
            self._show_subscription_management(call)  # Refresh the panel
        elif call.data == 'sub_check_all':
            # Check all users' subscription status
            checked = 0
            for user_id in list(self.stats['users']):
                if self._check_user_subscription(user_id):
                    checked += 1
            self.bot.answer_callback_query(call.id, f"تم فحص {checked} مستخدم مشترك من أصل {len(self.stats['users'])}")
    
    def _handle_message_edit_callback(self, call):
        """Handle message editing callbacks"""
        user_lang = get_user_language(call.from_user)
        
        message_types = {
            'msg_edit_start': 'start',
            'msg_edit_help': 'help',
            'msg_edit_error': 'error_invalid_url',
            'msg_edit_subscription': 'channel_subscription_required'
        }
        
        if call.data in message_types:
            message_type = message_types[call.data]
            self.waiting_for_message_edit[call.from_user.id] = message_type
            
            current_message = Config.MESSAGES[message_type][user_lang]
            prompt_text = Config.MESSAGES['edit_message_prompt'][user_lang].format(
                message_type=message_type,
                current_message=current_message[:200] + "..." if len(current_message) > 200 else current_message
            )
            
            keyboard = types.InlineKeyboardMarkup()
            back_btn = types.InlineKeyboardButton(
                Config.MESSAGES['admin_back_btn'][user_lang],
                callback_data='admin_back'
            )
            keyboard.add(back_btn)
            
            try:
                self.bot.edit_message_text(
                    prompt_text,
                    call.message.chat.id,
                    call.message.message_id,
                    reply_markup=keyboard
                )
            except:
                self.bot.send_message(call.message.chat.id, prompt_text, reply_markup=keyboard)
            
            self.bot.answer_callback_query(call.id)
    
    def _handle_channel_callback(self, call):
        """Handle channel settings callbacks"""
        user_lang = get_user_language(call.from_user)
        
        if call.data == 'channel_update':
            self.waiting_for_channel_change[call.from_user.id] = True
            keyboard = types.InlineKeyboardMarkup()
            back_btn = types.InlineKeyboardButton(
                Config.MESSAGES['admin_back_btn'][user_lang],
                callback_data='admin_back'
            )
            keyboard.add(back_btn)
            
            try:
                self.bot.edit_message_text(
                    Config.MESSAGES['change_channel_prompt'][user_lang],
                    call.message.chat.id,
                    call.message.message_id,
                    reply_markup=keyboard
                )
            except:
                self.bot.send_message(call.message.chat.id, Config.MESSAGES['change_channel_prompt'][user_lang], reply_markup=keyboard)
            
            self.bot.answer_callback_query(call.id)
        elif call.data == 'channel_test':
            try:
                required_channel = self.bot_settings.get('required_channel', Config.REQUIRED_CHANNEL)
                chat = self.bot.get_chat(required_channel)
                self.bot.answer_callback_query(call.id, f"✅ القناة متاحة: {chat.title}")
            except Exception as e:
                self.bot.answer_callback_query(call.id, f"❌ خطأ في الوصول للقناة: {str(e)}")
        elif call.data == 'channel_members':
            try:
                required_channel = self.bot_settings.get('required_channel', Config.REQUIRED_CHANNEL)
                member_count = self.bot.get_chat_member_count(required_channel)
                self.bot.answer_callback_query(call.id, f"👥 عدد الأعضاء: {member_count}")
            except Exception as e:
                self.bot.answer_callback_query(call.id, f"❌ لا يمكن عرض الأعضاء: {str(e)}")
