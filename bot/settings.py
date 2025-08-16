"""
Dynamic settings manager for the Telegram bot
"""

import json
import os
import logging

logger = logging.getLogger(__name__)

class DynamicSettings:
    """Manage dynamic bot settings that can be changed at runtime"""
    
    def __init__(self):
        self.settings_file = 'bot_settings.json'
        self.settings = self._load_settings()
    
    def _load_settings(self):
        """Load settings from file or create defaults"""
        default_settings = {
            'required_channel': '@Qurna',
            'required_channel_name': 'قناة المطور',
            'maintenance_mode': False,
            'subscription_required': True,
            'bot_status': 'online',
            'max_file_size': 50 * 1024 * 1024,
            'custom_messages': {}
        }
        
        try:
            if os.path.exists(self.settings_file):
                with open(self.settings_file, 'r', encoding='utf-8') as f:
                    loaded_settings = json.load(f)
                    # Merge with defaults to ensure all keys exist
                    default_settings.update(loaded_settings)
                    return default_settings
        except Exception as e:
            logger.error(f"Error loading settings: {e}")
        
        return default_settings
    
    def _save_settings(self):
        """Save current settings to file"""
        try:
            with open(self.settings_file, 'w', encoding='utf-8') as f:
                json.dump(self.settings, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"Error saving settings: {e}")
    
    def get(self, key, default=None):
        """Get a setting value"""
        return self.settings.get(key, default)
    
    def set(self, key, value):
        """Set a setting value and save to file"""
        self.settings[key] = value
        self._save_settings()
        logger.info(f"Setting updated: {key} = {value}")
    
    def update_channel(self, channel, channel_name=None):
        """Update required channel settings"""
        self.set('required_channel', channel)
        if channel_name:
            self.set('required_channel_name', channel_name)
    
    def toggle_maintenance(self):
        """Toggle maintenance mode"""
        current = self.get('maintenance_mode', False)
        self.set('maintenance_mode', not current)
        return not current
    
    def toggle_subscription_required(self):
        """Toggle subscription requirement"""
        current = self.get('subscription_required', True)
        self.set('subscription_required', not current)
        return not current
    
    def update_custom_message(self, message_type, language, content):
        """Update a custom message"""
        if 'custom_messages' not in self.settings:
            self.settings['custom_messages'] = {}
        
        if message_type not in self.settings['custom_messages']:
            self.settings['custom_messages'][message_type] = {}
        
        self.settings['custom_messages'][message_type][language] = content
        self._save_settings()
    
    def get_custom_message(self, message_type, language, default=None):
        """Get a custom message"""
        return self.settings.get('custom_messages', {}).get(message_type, {}).get(language, default)

# Global settings instance
bot_settings = DynamicSettings()