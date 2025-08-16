"""
Configuration settings for the Telegram Video Downloader Bot
"""

import os

class Config:
    """Configuration class for bot settings"""
    
    # Telegram Bot Token (get from BotFather)
    BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN', 'your_bot_token_here')
    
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
            'ar': "🎬 أهلاً بك في بوت تحميل الفيديو!\n\nأرسل لي رابط فيديو من يوتيوب، إنستغرام، تيك توك، أو تويتر وسأقوم بتحميله لك.\n\nاستخدم /help للمزيد من المعلومات."
        },
        'help': {
            'en': "🤖 Video Downloader Bot Help\n\n📋 Available Commands:\n/start - Start the bot\n/help - Show this help message\n/download <URL> - Download video from URL\n\n📱 Supported Platforms:\n• YouTube\n• Instagram\n• TikTok\n• Twitter/X\n\n💡 Just send me a video URL and I'll handle the rest!",
            'ar': "🤖 مساعدة بوت تحميل الفيديو\n\n📋 الأوامر المتاحة:\n/start - بدء البوت\n/help - عرض رسالة المساعدة\n/download <رابط> - تحميل فيديو من الرابط\n\n📱 المنصات المدعومة:\n• يوتيوب\n• إنستغرام\n• تيك توك\n• تويتر/إكس\n\n💡 فقط أرسل لي رابط الفيديو وسأتولى الباقي!"
        },
        'downloading': {
            'en': "⬇️ Downloading video...\nPlease wait, this may take a few moments.",
            'ar': "⬇️ جاري تحميل الفيديو...\nيرجى الانتظار، قد يستغرق هذا بضع دقائق."
        },
        'uploading': {
            'en': "⬆️ Uploading video to Telegram...",
            'ar': "⬆️ جاري رفع الفيديو إلى تيليجرام..."
        },
        'success': {
            'en': "✅ Video downloaded successfully!",
            'ar': "✅ تم تحميل الفيديو بنجاح!"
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
