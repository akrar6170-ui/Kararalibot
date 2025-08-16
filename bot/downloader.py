"""
Video downloader service using yt-dlp
"""

import asyncio
import concurrent.futures
import logging
import os
import yt_dlp
from pathlib import Path
from config import Config

logger = logging.getLogger(__name__)

class VideoDownloader:
    """Handles video downloading from various platforms"""
    
    def __init__(self):
        self.temp_dir = Path(Config.TEMP_DIR)
        self.temp_dir.mkdir(exist_ok=True)
    
    def download_video_sync(self, url: str, user_id: int, audio_only: bool = False) -> tuple[str | None, str | None]:
        """
        Download video from URL synchronously
        
        Args:
            url: Video URL to download
            user_id: Telegram user ID for unique file naming
            
        Returns:
            Tuple of (file_path, video_title) or (None, None) if failed
        """
        try:
            # Create unique download directory for this user/session
            download_dir = self.temp_dir / f"user_{user_id}"
            download_dir.mkdir(exist_ok=True)
            
            # Configure yt-dlp options
            if audio_only:
                ydl_opts = {
                    'format': 'bestaudio/best',
                    'outtmpl': str(download_dir / '%(title)s.%(ext)s'),
                    'restrictfilenames': True,  # Use only ASCII characters in filenames
                    'noplaylist': True,  # Download single video only
                    'extractaudio': True,  # Extract audio
                    'audioformat': 'mp3',  # Convert to MP3
                    'audioquality': '192',  # Good quality
                    'writeinfojson': False,  # Don't write info files
                    'writesubtitles': False,  # Don't download subtitles
                    'writeautomaticsub': False,  # Don't download auto-generated subtitles
                    'ignoreerrors': False,  # Stop on errors
                    'no_warnings': False,
                    'quiet': False,
                    'verbose': False,
                }
            else:
                ydl_opts = {
                    'format': 'best[filesize<50M]/best',  # Prefer files under 50MB
                    'outtmpl': str(download_dir / '%(title)s.%(ext)s'),
                    'restrictfilenames': True,  # Use only ASCII characters in filenames
                    'noplaylist': True,  # Download single video only
                    'extractaudio': False,  # Keep video
                    'writeinfojson': False,  # Don't write info files
                    'writesubtitles': False,  # Don't download subtitles
                    'writeautomaticsub': False,  # Don't download auto-generated subtitles
                    'ignoreerrors': False,  # Stop on errors
                    'no_warnings': False,
                    'quiet': False,
                    'verbose': False,
                }
            
            # Download with yt-dlp
            file_path, title = self._download_with_ytdlp(url, ydl_opts, download_dir, audio_only)
            
            return file_path, title
            
        except Exception as e:
            logger.error(f"Error downloading video from {url}: {e}")
            return None, None
    
    async def download_video(self, url: str, user_id: int, audio_only: bool = False) -> tuple[str | None, str | None]:
        """
        Download video from URL and return file path and title
        
        Args:
            url: Video URL to download
            user_id: Telegram user ID for unique file naming
            
        Returns:
            Tuple of (file_path, video_title) or (None, None) if failed
        """
        try:
            # Create unique download directory for this user/session
            download_dir = self.temp_dir / f"user_{user_id}"
            download_dir.mkdir(exist_ok=True)
            
            # Configure yt-dlp options
            ydl_opts = {
                'format': 'best[filesize<50M]/best',  # Prefer files under 50MB
                'outtmpl': str(download_dir / '%(title)s.%(ext)s'),
                'restrictfilenames': True,  # Use only ASCII characters in filenames
                'noplaylist': True,  # Download single video only
                'extractaudio': False,  # Keep video
                'writeinfojson': False,  # Don't write info files
                'writesubtitles': False,  # Don't download subtitles
                'writeautomaticsub': False,  # Don't download auto-generated subtitles
                'ignoreerrors': False,  # Stop on errors
                'no_warnings': False,
                'quiet': False,
                'verbose': False,
            }
            
            # Run yt-dlp in executor to avoid blocking
            loop = asyncio.get_event_loop()
            file_path, title = await loop.run_in_executor(
                None, self._download_with_ytdlp, url, ydl_opts, download_dir, audio_only
            )
            
            return file_path, title
            
        except Exception as e:
            logger.error(f"Error downloading video from {url}: {e}")
            return None, None
    
    def _download_with_ytdlp(self, url: str, ydl_opts: dict, download_dir, audio_only: bool = False) -> tuple[str | None, str | None]:
        """
        Download video using yt-dlp (runs in executor)
        
        Returns:
            Tuple of (file_path, video_title)
        """
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                # Extract video info first
                info = ydl.extract_info(url, download=False)
                title = info.get('title', 'Unknown Title') if info else 'Unknown Title'
                
                # Check if video is too long (optional size check)
                duration = info.get('duration', 0) if info else 0
                if duration and duration > 1800:  # 30 minutes limit
                    logger.warning(f"Video too long: {duration} seconds")
                    # Still proceed with download, let file size check handle it
                
                # Download the video
                ydl.download([url])
                
                # Find the downloaded file
                if audio_only:
                    # Look for audio files first
                    downloaded_files = list(download_dir.glob('*.mp3')) + list(download_dir.glob('*.m4a')) + list(download_dir.glob('*.webm')) + list(download_dir.glob('*.opus'))
                    if not downloaded_files:
                        downloaded_files = list(download_dir.glob('*'))
                else:
                    downloaded_files = list(download_dir.glob('*'))
                
                if not downloaded_files:
                    raise Exception("No files were downloaded")
                
                # Return the first (and should be only) downloaded file
                file_path = str(downloaded_files[0])
                
                logger.info(f"Successfully downloaded: {title}")
                return file_path, title
                
        except yt_dlp.DownloadError as e:
            logger.error(f"yt-dlp download error: {e}")
            raise Exception(f"Download failed: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected error in download: {e}")
            raise
    
    def get_video_info(self, url: str) -> dict:
        """
        Get video information without downloading
        
        Args:
            url: Video URL
            
        Returns:
            Dictionary with video information
        """
        try:
            ydl_opts = {
                'quiet': True,
                'no_warnings': True,
            }
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)
                
                return {
                    'title': info.get('title', 'Unknown') if info else 'Unknown',
                    'duration': info.get('duration', 0) if info else 0,
                    'uploader': info.get('uploader', 'Unknown') if info else 'Unknown',
                    'view_count': info.get('view_count', 0) if info else 0,
                    'like_count': info.get('like_count', 0) if info else 0,
                    'description': info.get('description', '') if info else ''
                }
                
        except Exception as e:
            logger.error(f"Error getting video info: {e}")
            return {}
