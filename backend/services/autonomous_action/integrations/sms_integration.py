"""SMS integration (Twilio)."""
from typing import Dict, Any, Optional
import logging
import os

try:
    from twilio.rest import Client as TwilioClient
    TWILIO_AVAILABLE = True
except ImportError:
    TWILIO_AVAILABLE = False
    TwilioClient = None

logger = logging.getLogger(__name__)


class SMSIntegration:
    """SMS integration using Twilio."""
    
    def __init__(self, dry_run: bool = False):
        """
        Initialize SMS integration.
        
        Args:
            dry_run: Enable dry-run mode
        """
        self.dry_run = dry_run
        
        if TWILIO_AVAILABLE:
            account_sid = os.getenv('TWILIO_ACCOUNT_SID', '')
            auth_token = os.getenv('TWILIO_AUTH_TOKEN', '')
            self.twilio_client = TwilioClient(account_sid, auth_token)
            self.from_number = os.getenv('TWILIO_FROM_NUMBER', '')
            logger.info("Initialized Twilio integration")
        else:
            self.twilio_client = None
            self.from_number = ''
            logger.warning("Twilio library not available - using mock")
    
    async def send_payment_link(
        self,
        to_phone: str,
        payment_link: str,
        amount: float
    ) -> bool:
        """Send payment link via SMS."""
        if self.dry_run:
            logger.info(f"[DRY RUN] Would send payment link SMS to {to_phone}")
            return True
        
        if not TWILIO_AVAILABLE or not self.twilio_client:
            logger.warning(f"Would send payment link SMS to {to_phone}")
            return True
        
        try:
            message = self.twilio_client.messages.create(
                body=f"Payment required: ${amount:.2f}. Pay here: {payment_link}",
                from_=self.from_number,
                to=to_phone
            )
            
            logger.info(f"Payment link SMS sent to {to_phone}: {message.sid}")
            return True
        
        except Exception as e:
            logger.error(f"Error sending SMS: {e}")
            return False

