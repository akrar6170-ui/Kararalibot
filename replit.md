# Overview

A Telegram bot that downloads videos from popular social media platforms including YouTube, Instagram, TikTok, and Twitter. The bot accepts video URLs from users and processes them using yt-dlp to download and send the videos back through Telegram. It supports both English and Arabic languages, includes format selection (video/audio MP3), mandatory channel subscription, interactive admin panel, and file size restrictions to comply with Telegram's limitations.

# User Preferences

Preferred communication style: Simple, everyday language.

# System Architecture

## Bot Framework
- **Telegram Bot API**: Uses python-telegram-bot library for handling Telegram interactions
- **Async/Await Pattern**: Implements asynchronous programming for handling multiple concurrent downloads
- **Command and Message Handlers**: Separates different types of user interactions (commands vs. URL messages)

## Download Engine
- **yt-dlp Integration**: Leverages yt-dlp library as the core video extraction engine
- **Platform Support**: Configured to handle YouTube, Instagram, TikTok, and Twitter URLs
- **File Size Management**: Implements 50MB file size limit to comply with Telegram's restrictions
- **Temporary Storage**: Uses local filesystem for temporary video storage during processing

## Configuration Management
- **Environment Variables**: Bot token and sensitive data managed through environment variables
- **Centralized Config**: Single configuration class containing all bot settings, messages, and platform definitions
- **Multi-language Support**: Structured message system supporting English and Arabic languages

## File Management
- **User-specific Directories**: Creates separate temporary directories for each user to prevent conflicts
- **Automatic Cleanup**: Implements file cleanup utilities to manage temporary storage
- **Filename Sanitization**: Uses ASCII-only filenames to prevent encoding issues

## Error Handling
- **URL Validation**: Checks URLs against supported platforms before processing
- **Graceful Degradation**: Handles download failures and network issues with user-friendly error messages
- **Logging System**: Comprehensive logging for debugging and monitoring bot operations
- **Callback Query Protection**: Enhanced error handling for inline keyboard interactions

## Security Considerations
- **File Size Limits**: Prevents abuse through large file downloads
- **Platform Restrictions**: Only allows downloads from whitelisted platforms
- **User Isolation**: Separates user sessions to prevent data leakage
- **Mandatory Channel Subscription**: Ensures users join required channel before using bot features
- **Admin Authorization**: Restricts administrative functions to authorized users only

## New Features (Latest Update)
- **Advanced Admin Control Panel**: Comprehensive admin interface with navigation capabilities including:
  - **Bot Control System**: Maintenance mode toggle, cache clearing, and bot restart functionality
  - **Subscription Management**: Dynamic subscription requirement control with channel switching
  - **Message Editor**: Live editing of bot messages including start, help, error, and subscription messages
  - **Channel Settings**: Channel testing, member count viewing, and channel configuration management
- **Interactive Admin Panel**: Touch-friendly admin interface with enhanced inline keyboards
- **Format Selection Interface**: Users can choose between video download or MP3 audio extraction
- **Mandatory Channel Subscription**: Configurable subscription requirement with real-time toggle
- **Enhanced Statistics**: Detailed user analytics including daily active users and new registrations
- **Broadcast System**: Interactive broadcast message system for admin communications
- **User Management Panel**: Administrative tools for monitoring user activity and growth
- **Settings Panel**: Configuration display for bot administrators
- **Maintenance Mode**: Admin-only access during maintenance periods
- **Real-time Configuration**: Live bot configuration changes without restart requirement

# External Dependencies

## Core Libraries
- **python-telegram-bot**: Telegram Bot API wrapper for Python
- **yt-dlp**: Video extraction library supporting multiple platforms
- **asyncio**: Python's asynchronous I/O framework

## Platform APIs
- **Telegram Bot API**: For sending/receiving messages and files
- **YouTube**: Video extraction through yt-dlp
- **Instagram**: Video extraction through yt-dlp
- **TikTok**: Video extraction through yt-dlp
- **Twitter/X**: Video extraction through yt-dlp

## System Dependencies
- **Local Filesystem**: Temporary storage for downloaded videos
- **Python 3.8+**: Runtime environment
- **Network Access**: Required for downloading videos from external platforms

## Environment Configuration
- **TELEGRAM_BOT_TOKEN**: Required environment variable for bot authentication
- **Temp Directory**: Local storage for temporary files during processing