"""
Configuration settings for the Telegram Video Downloader Bot
"""

import os

class Config:
    """Configuration class for bot settings"""
    
    # Telegram Bot Token (get from BotFather)
    BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN', 'your_bot_token_here')
    
    # Admin User ID (replace with your Telegram user ID)
    ADMIN_USER_ID = int(os.getenv('ADMIN_USER_ID', '675212033'))
    
    # Download settings
    MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB limit for Telegram
    TEMP_DIR = 'temp'
    
    # Supported platforms
    SUPPORTED_PLATFORMS = [
        'youtube.com', 'youtu.be',
        'instagram.com', 'instagr.am',
        'tiktok.com', 'vm.tiktok.com',
        'twitter.com', 'x.com'
    ]
    
    # Messages
    MESSAGES = {
        'start': {
            'en': "🎬 Welcome to Video Downloader Bot!\n\nSend me a video URL from YouTube, Instagram, TikTok, or Twitter and I'll download it for you.\n\nUse /help for more information.",
            'ar': "🎬 أهلاً بك في بوت تحميل الفيديو!\n\nأرسل لي رابط فيديو من يوتيوب، إنستغرام، تيك توك، أو تويتر وسأقوم بتحميله لك.\n\nالمطور @Qurna"
        },
        'help': {
            'en': "🤖 Video Downloader Bot Help\n\n📋 Available Commands:\n/start - Start the bot\n/help - Show this help message\n/download <URL> - Download video from URL\n/mp3 <URL> - Download audio as MP3\n\n📱 Supported Platforms:\n• YouTube\n• Instagram\n• TikTok\n• Twitter/X\n\n💡 Just send me a video URL and I'll handle the rest!",
            'ar': "🤖 مساعدة بوت تحميل الفيديو\n\n📋 الأوامر المتاحة:\n/start - بدء البوت\n/help - عرض رسالة المساعدة\n/download <رابط> - تحميل فيديو من الرابط\n/mp3 <رابط> - تحميل الصوت كملف MP3\n\n📱 المنصات المدعومة:\n• يوتيوب\n• إنستغرام\n• تيك توك\n• تويتر/إكس\n\n💡 فقط أرسل لي رابط الفيديو وسأتولى الباقي!"
        },
        'downloading': {
            'en': "⬇️ Downloading video...\nPlease wait, this may take a few moments.",
            'ar': "⬇️ جاري تحميل الفيديو...\nيرجى الانتظار، قد يستغرق هذا بضع دقائق."
        },
        'downloading_audio': {
            'en': "🎵 Downloading audio...\nPlease wait, this may take a few moments.",
            'ar': "🎵 جاري تحميل الصوت...\nيرجى الانتظار، قد يستغرق هذا بضع دقائق."
        },
        'uploading': {
            'en': "⬆️ Uploading video to Telegram...",
            'ar': "⬆️ جاري رفع الفيديو إلى تيليجرام..."
        },
        'uploading_audio': {
            'en': "⬆️ Uploading audio to Telegram...",
            'ar': "⬆️ جاري رفع الصوت إلى تيليجرام..."
        },
        'success': {
            'en': "✅ Video downloaded successfully!",
            'ar': "✅ تم تحميل الفيديو بنجاح!"
        },
        'success_audio': {
            'en': "✅ Audio downloaded successfully!",
            'ar': "✅ تم تحميل الصوت بنجاح!"
        },
        'choose_format': {
            'en': "🎬 Choose download format for this video:",
            'ar': "🎬 اختر صيغة التحميل لهذا الفيديو:"
        },
        'admin_panel': {
            'en': "🔧 Admin Panel\n\n📊 Bot Statistics:\n• Total users: {users}\n• Videos downloaded: {videos}\n• Audio files downloaded: {audio}\n\n⚙️ Available Commands:\n/stats - Show detailed statistics\n/broadcast - Send message to all users\n/restart - Restart bot",
            'ar': "🔧 لوحة الإدارة\n\n📊 إحصائيات البوت:\n• إجمالي المستخدمين: {users}\n• مقاطع الفيديو المحملة: {videos}\n• الملفات الصوتية المحملة: {audio}\n\n⚙️ الأوامر المتاحة:\n/stats - عرض الإحصائيات التفصيلية\n/broadcast - إرسال رسالة لجميع المستخدمين\n/restart - إعادة تشغيل البوت"
        },
        'not_admin': {
            'en': "❌ You don't have permission to use this command.",
            'ar': "❌ ليس لديك صلاحية لاستخدام هذا الأمر."
        },
        'stats': {
            'en': "📊 Detailed Bot Statistics\n\n👥 Users: {users}\n🎬 Videos: {videos}\n🎵 Audio: {audio}\n⏰ Uptime: {uptime}\n💾 Storage: {storage}",
            'ar': "📊 إحصائيات البوت التفصيلية\n\n👥 المستخدمين: {users}\n🎬 الفيديوهات: {videos}\n🎵 الصوتيات: {audio}\n⏰ مدة التشغيل: {uptime}\n💾 التخزين: {storage}"
        },
        'error_invalid_url': {
            'en': "❌ Invalid URL or unsupported platform.\n\nSupported platforms: YouTube, Instagram, TikTok, Twitter",
            'ar': "❌ رابط غير صحيح أو منصة غير مدعومة.\n\nالمنصات المدعومة: يوتيوب، إنستغرام، تيك توك، تويتر"
        },
        'error_download_failed': {
            'en': "❌ Failed to download video. Please check the URL and try again.",
            'ar': "❌ فشل في تحميل الفيديو. يرجى التحقق من الرابط والمحاولة مرة أخرى."
        },
        'error_file_too_large': {
            'en': "❌ Video file is too large (>50MB). Telegram has file size limits.",
            'ar': "❌ ملف الفيديو كبير جداً (>50 ميجابايت). تيليجرام لديه حدود لحجم الملفات."
        },
        'error_upload_failed': {
            'en': "❌ Failed to upload video to Telegram. Please try again.",
            'ar': "❌ فشل في رفع الفيديو إلى تيليجرام. يرجى المحاولة مرة أخرى."
        }
    }
