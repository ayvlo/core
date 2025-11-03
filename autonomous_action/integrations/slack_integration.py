"""Slack API integration for team alerts."""
from typing import Dict, Any, Optional, List
import logging
import os

try:
    from slack_sdk import WebClient
    from slack_sdk.errors import SlackApiError
    SLACK_AVAILABLE = True
except ImportError:
    SLACK_AVAILABLE = False
    WebClient = None

logger = logging.getLogger(__name__)


class SlackIntegration:
    """Slack integration for team alerts."""
    
    def __init__(self, dry_run: bool = False):
        """
        Initialize Slack integration.
        
        Args:
            dry_run: Enable dry-run mode
        """
        self.dry_run = dry_run
        
        if SLACK_AVAILABLE:
            self.slack_client = WebClient(token=os.getenv('SLACK_BOT_TOKEN', ''))
            self.default_channel = os.getenv('SLACK_CHANNEL', '#alerts')
            logger.info("Initialized Slack integration")
        else:
            self.slack_client = None
            self.default_channel = '#alerts'
            logger.warning("Slack library not available - using mock")
    
    async def send_alert(
        self,
        message: str,
        channel: Optional[str] = None,
        severity: str = "medium"
    ) -> bool:
        """
        Send alert to Slack channel.
        
        Args:
            message: Alert message
            channel: Slack channel (defaults to configured channel)
            severity: Alert severity (low, medium, high, critical)
            
        Returns:
            True if sent successfully
        """
        if self.dry_run:
            logger.info(f"[DRY RUN] Would send Slack alert to {channel or self.default_channel}")
            return True
        
        if not SLACK_AVAILABLE or not self.slack_client:
            logger.warning(f"Would send Slack alert: {message}")
            return True
        
        try:
            channel = channel or self.default_channel
            
            # Format message based on severity
            emoji_map = {
                'low': 'ℹ️',
                'medium': '⚠️',
                'high': '🔴',
                'critical': '🚨'
            }
            emoji = emoji_map.get(severity, '⚠️')
            
            formatted_message = f"{emoji} {message}"
            
            response = self.slack_client.chat_postMessage(
                channel=channel,
                text=formatted_message
            )
            
            logger.info(f"Slack alert sent to {channel}")
            return response['ok']
        
        except Exception as e:
            logger.error(f"Error sending Slack alert: {e}")
            return False

