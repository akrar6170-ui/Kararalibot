"""
Utility functions for the Telegram video downloader bot
"""

import os
import logging
import re
# We'll use the user object from pyTelegramBotAPI directly
from config import Config

logger = logging.getLogger(__name__)

def is_supported_url(url: str) -> bool:
    """
    Check if the URL is from a supported platform
    
    Args:
        url: URL to check
        
    Returns:
        True if URL is supported, False otherwise
    """
    if not url:
        return False
    
    url_lower = url.lower()
    
    # Check if URL contains any supported platform domain
    for platform in Config.SUPPORTED_PLATFORMS:
        if platform in url_lower:
            return True
    
    return False

def get_user_language(user) -> str:
    """
    Determine user's preferred language
    
    Args:
        user: Telegram User object
        
    Returns:
        Language code ('en' or 'ar')
    """
    if not user:
        return 'en'
    
    # Check user's language code
    language_code = getattr(user, 'language_code', 'en') if user else 'en'
    
    if language_code and language_code.startswith('ar'):
        return 'ar'
    
    return 'en'

def cleanup_file(file_path: str) -> None:
    """
    Safely delete a file
    
    Args:
        file_path: Path to file to delete
    """
    try:
        if file_path and os.path.exists(file_path):
            os.remove(file_path)
            logger.info(f"Cleaned up file: {file_path}")
    except Exception as e:
        logger.error(f"Error cleaning up file {file_path}: {e}")

def cleanup_user_directory(user_id: int) -> None:
    """
    Clean up all files in user's temporary directory
    
    Args:
        user_id: Telegram user ID
    """
    try:
        user_dir = os.path.join(Config.TEMP_DIR, f"user_{user_id}")
        if os.path.exists(user_dir):
            for file_name in os.listdir(user_dir):
                file_path = os.path.join(user_dir, file_name)
                if os.path.isfile(file_path):
                    os.remove(file_path)
            os.rmdir(user_dir)
            logger.info(f"Cleaned up user directory: {user_dir}")
    except Exception as e:
        logger.error(f"Error cleaning up user directory for {user_id}: {e}")

def format_file_size(size_bytes: int) -> str:
    """
    Format file size in human readable format
    
    Args:
        size_bytes: Size in bytes
        
    Returns:
        Formatted size string
    """
    if size_bytes == 0:
        return "0 B"
    
    size_names = ["B", "KB", "MB", "GB"]
    i = 0
    size_float = float(size_bytes)
    while size_float >= 1024 and i < len(size_names) - 1:
        size_float /= 1024.0
        i += 1
    
    return f"{size_float:.1f} {size_names[i]}"

def extract_urls_from_text(text: str) -> list[str]:
    """
    Extract all URLs from text
    
    Args:
        text: Text to search for URLs
        
    Returns:
        List of URLs found in text
    """
    url_pattern = r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+'
    return re.findall(url_pattern, text)

def sanitize_filename(filename: str) -> str:
    """
    Sanitize filename by removing invalid characters
    
    Args:
        filename: Original filename
        
    Returns:
        Sanitized filename safe for filesystem
    """
    # Remove or replace invalid characters
    invalid_chars = '<>:"/\\|?*'
    for char in invalid_chars:
        filename = filename.replace(char, '_')
    
    # Remove leading/trailing dots and spaces
    filename = filename.strip('. ')
    
    # Limit length
    if len(filename) > 200:
        filename = filename[:200]
    
    return filename

def is_video_file(file_path: str) -> bool:
    """
    Check if file is a video file based on extension
    
    Args:
        file_path: Path to file
        
    Returns:
        True if file appears to be a video
    """
    video_extensions = {'.mp4', '.avi', '.mkv', '.mov', '.wmv', '.flv', '.webm', '.m4v'}
    
    if not file_path:
        return False
    
    file_extension = os.path.splitext(file_path.lower())[1]
    return file_extension in video_extensions

def get_video_duration_str(duration_seconds: int) -> str:
    """
    Convert duration in seconds to human readable format
    
    Args:
        duration_seconds: Duration in seconds
        
    Returns:
        Formatted duration string (e.g., "5:30" or "1:23:45")
    """
    if duration_seconds <= 0:
        return "Unknown"
    
    hours = duration_seconds // 3600
    minutes = (duration_seconds % 3600) // 60
    seconds = duration_seconds % 60
    
    if hours > 0:
        return f"{hours}:{minutes:02d}:{seconds:02d}"
    else:
        return f"{minutes}:{seconds:02d}"
