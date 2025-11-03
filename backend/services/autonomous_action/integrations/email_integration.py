"""Email integration (SendGrid/Postmark)."""
from typing import Dict, Any, Optional
import logging
import os

try:
    from sendgrid import SendGridAPIClient
    from sendgrid.helpers.mail import Mail
    SENDGRID_AVAILABLE = True
except ImportError:
    SENDGRID_AVAILABLE = False
    SendGridAPIClient = None
    Mail = None

logger = logging.getLogger(__name__)


class EmailIntegration:
    """Email integration using SendGrid."""
    
    def __init__(self, dry_run: bool = False):
        """
        Initialize email integration.
        
        Args:
            dry_run: Enable dry-run mode
        """
        self.dry_run = dry_run
        
        if SENDGRID_AVAILABLE:
            self.sendgrid_client = SendGridAPIClient(api_key=os.getenv('SENDGRID_API_KEY', ''))
            logger.info("Initialized SendGrid integration")
        else:
            self.sendgrid_client = None
            logger.warning("SendGrid library not available - using mock")
    
    async def send_payment_link(
        self,
        to_email: str,
        payment_link: str,
        amount: float
    ) -> bool:
        """Send payment link via email."""
        if self.dry_run:
            logger.info(f"[DRY RUN] Would send payment link email to {to_email}")
            return True
        
        if not SENDGRID_AVAILABLE or not self.sendgrid_client:
            logger.warning(f"Would send payment link email to {to_email}")
            return True
        
        try:
            message = Mail(
                from_email=os.getenv('SENDGRID_FROM_EMAIL', 'noreply@example.com'),
                to_emails=to_email,
                subject='Payment Required - Action Needed',
                html_content=f"""
                <h2>Payment Required</h2>
                <p>Please complete your payment of ${amount:.2f} using the link below:</p>
                <p><a href="{payment_link}">Pay Now</a></p>
                """
            )
            
            response = self.sendgrid_client.send(message)
            
            if response.status_code in [200, 201, 202]:
                logger.info(f"Payment link email sent to {to_email}")
                return True
            else:
                logger.error(f"Failed to send email: {response.status_code}")
                return False
        
        except Exception as e:
            logger.error(f"Error sending payment link email: {e}")
            return False
    
    async def send_payment_plan(
        self,
        to_email: str,
        payment_plan: Dict[str, Any],
        total_amount: float,
        installment_amount: float
    ) -> bool:
        """Send payment plan details via email."""
        if self.dry_run:
            logger.info(f"[DRY RUN] Would send payment plan email to {to_email}")
            return True
        
        if not SENDGRID_AVAILABLE or not self.sendgrid_client:
            logger.warning(f"Would send payment plan email to {to_email}")
            return True
        
        try:
            installments = payment_plan.get('installments', 3)
            
            message = Mail(
                from_email=os.getenv('SENDGRID_FROM_EMAIL', 'noreply@example.com'),
                to_emails=to_email,
                subject='Payment Plan Created',
                html_content=f"""
                <h2>Payment Plan Created</h2>
                <p>Your payment plan has been created:</p>
                <ul>
                    <li>Total Amount: ${total_amount:.2f}</li>
                    <li>Number of Installments: {installments}</li>
                    <li>Installment Amount: ${installment_amount:.2f}</li>
                </ul>
                """
            )
            
            response = self.sendgrid_client.send(message)
            
            return response.status_code in [200, 201, 202]
        
        except Exception as e:
            logger.error(f"Error sending payment plan email: {e}")
            return False
    
    async def send_retention_offer(
        self,
        to_email: str,
        discount: float = 0.1
    ) -> bool:
        """Send retention offer via email."""
        if self.dry_run:
            logger.info(f"[DRY RUN] Would send retention offer email to {to_email}")
            return True
        
        if not SENDGRID_AVAILABLE or not self.sendgrid_client:
            logger.warning(f"Would send retention offer email to {to_email}")
            return True
        
        try:
            message = Mail(
                from_email=os.getenv('SENDGRID_FROM_EMAIL', 'noreply@example.com'),
                to_emails=to_email,
                subject='Special Offer - We Want You Back!',
                html_content=f"""
                <h2>Special Retention Offer</h2>
                <p>We'd love to have you back! Use code RETENTION for {discount*100:.0f}% off your next billing cycle.</p>
                """
            )
            
            response = self.sendgrid_client.send(message)
            return response.status_code in [200, 201, 202]
        
        except Exception as e:
            logger.error(f"Error sending retention email: {e}")
            return False

