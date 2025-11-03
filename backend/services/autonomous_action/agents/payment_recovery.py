"""Payment Recovery Agent - Intelligent retry logic for failed payments."""
from typing import Dict, Any, Optional, List
import logging
import asyncio
from datetime import datetime, timedelta
from enum import Enum

from backend.services.autonomous_action.agents.base_agent import BaseAgent
from backend.services.autonomous_action.integrations.stripe_integration import StripeIntegration
from backend.services.autonomous_action.integrations.email_integration import EmailIntegration
from backend.services.autonomous_action.integrations.sms_integration import SMSIntegration

logger = logging.getLogger(__name__)


class RetryStrategy(Enum):
    """Payment retry strategies."""
    SAME_CARD = "same_card"
    BACKUP_PAYMENT_METHOD = "backup_payment_method"
    PAYMENT_LINK = "payment_link"
    PAYMENT_PLAN = "payment_plan"


class PaymentRecoveryAgent(BaseAgent):
    """
    Payment Recovery Agent - Intelligent retry logic for failed payments.
    
    Features:
    - Smart retry timing (avoid declined cards at month end)
    - Multiple retry strategies
    - Backup payment methods
    - Payment plan negotiation
    """
    
    def __init__(self, dry_run: bool = False):
        """Initialize payment recovery agent."""
        super().__init__(dry_run=dry_run)
        self.stripe = StripeIntegration(dry_run=dry_run)
        self.email = EmailIntegration(dry_run=dry_run)
        self.sms = SMSIntegration(dry_run=dry_run)
    
    async def execute(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute payment recovery.
        
        Args:
            params: Dictionary with:
                - customer: Customer ID or object
                - amount: Payment amount
                - invoice_id: Optional invoice ID
                - reason: Failure reason
                
        Returns:
            Dictionary with execution result
        """
        try:
            customer = params.get('customer')
            amount = params.get('amount')
            invoice_id = params.get('invoice_id')
            reason = params.get('reason', 'payment_failed')
            
            if not customer or not amount:
                return {
                    'success': False,
                    'message': 'Missing required parameters: customer and amount',
                    'data': {},
                    'error': 'missing_parameters'
                }
            
            logger.info(f"Attempting payment recovery for customer {customer}, amount: ${amount}")
            
            # Check retry eligibility
            if not await self.is_eligible_for_retry(customer):
                return {
                    'success': False,
                    'message': 'Customer not eligible for retry',
                    'data': {},
                    'error': 'not_eligible'
                }
            
            # Calculate optimal retry time
            optimal_time = self.calculate_optimal_retry_time(customer)
            
            # Wait if needed
            wait_time = (optimal_time - datetime.utcnow()).total_seconds()
            if wait_time > 0:
                logger.info(f"Waiting {wait_time:.0f} seconds for optimal retry time")
                await asyncio.sleep(min(wait_time, 3600))  # Cap at 1 hour
            
            # Try multiple strategies in order
            strategies = [
                self.retry_with_same_card,
                self.retry_with_backup_payment_method,
                self.send_payment_link,
                self.negotiate_payment_plan
            ]
            
            for strategy in strategies:
                try:
                    result = await strategy(customer, amount, invoice_id)
                    if result.get('success', False):
                        self._update_stats(success=True)
                        return result
                except Exception as e:
                    logger.error(f"Strategy {strategy.__name__} failed: {e}")
                    continue
            
            # All strategies failed
            self._update_stats(success=False)
            return {
                'success': False,
                'message': 'All payment recovery strategies failed',
                'data': {'strategies_tried': len(strategies)},
                'error': 'all_strategies_failed'
            }
        
        except Exception as e:
            logger.error(f"Error in payment recovery: {e}", exc_info=True)
            self._update_stats(success=False)
            return {
                'success': False,
                'message': f'Exception during payment recovery: {str(e)}',
                'data': {},
                'error': str(e)
            }
    
    async def is_eligible_for_retry(self, customer: Any) -> bool:
        """
        Check if customer is eligible for retry.
        
        Args:
            customer: Customer ID or object
            
        Returns:
            True if eligible, False otherwise
        """
        try:
            # Get customer from Stripe
            customer_data = await self.stripe.get_customer(customer)
            
            if not customer_data:
                return False
            
            # Check retry count (max 3 retries)
            retry_count = customer_data.get('metadata', {}).get('retry_count', 0)
            if retry_count >= 3:
                logger.info(f"Customer {customer} exceeded max retry count")
                return False
            
            # Check if account is active
            if customer_data.get('delinquent', False):
                logger.info(f"Customer {customer} account is delinquent")
                # Still allow retry but might need different strategy
            
            return True
            
        except Exception as e:
            logger.error(f"Error checking retry eligibility: {e}")
            return False
    
    def calculate_optimal_retry_time(self, customer: Any) -> datetime:
        """
        Calculate optimal retry time.
        
        Avoids retrying at month end when cards are more likely to be declined
        due to lack of funds.
        
        Args:
            customer: Customer ID or object
            
        Returns:
            Optimal datetime for retry
        """
        now = datetime.utcnow()
        
        # Avoid month-end (last 3 days of month)
        day_of_month = now.day
        if day_of_month >= 28:
            # Schedule for next month, early in the month
            optimal_time = (now + timedelta(days=5)).replace(day=5)
        else:
            # Schedule for a few days later (not same day)
            optimal_time = now + timedelta(days=2)
        
        # Avoid weekends (retry on weekdays)
        while optimal_time.weekday() >= 5:  # Saturday = 5, Sunday = 6
            optimal_time += timedelta(days=1)
        
        # Avoid early morning or late night (business hours)
        if optimal_time.hour < 9:
            optimal_time = optimal_time.replace(hour=10, minute=0)
        elif optimal_time.hour >= 20:
            optimal_time = optimal_time.replace(hour=14, minute=0) + timedelta(days=1)
        
        return optimal_time
    
    async def retry_with_same_card(
        self,
        customer: Any,
        amount: float,
        invoice_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Retry payment with same card.
        
        Args:
            customer: Customer ID
            amount: Payment amount
            invoice_id: Optional invoice ID
            
        Returns:
            Dictionary with result
        """
        logger.info(f"Retrying payment with same card for customer {customer}")
        
        try:
            result = await self.stripe.retry_payment(
                customer=customer,
                amount=amount,
                invoice_id=invoice_id
            )
            
            if result.get('success', False):
                return {
                    'success': True,
                    'message': 'Payment recovered with same card',
                    'data': {
                        'strategy': 'same_card',
                        'payment_intent_id': result.get('payment_intent_id'),
                        'amount': amount
                    }
                }
            else:
                return {
                    'success': False,
                    'message': result.get('message', 'Payment retry failed'),
                    'data': {'strategy': 'same_card'}
                }
        
        except Exception as e:
            logger.error(f"Error retrying with same card: {e}")
            return {
                'success': False,
                'message': f'Error: {str(e)}',
                'data': {'strategy': 'same_card'},
                'error': str(e)
            }
    
    async def retry_with_backup_payment_method(
        self,
        customer: Any,
        amount: float,
        invoice_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Retry payment with backup payment method.
        
        Args:
            customer: Customer ID
            amount: Payment amount
            invoice_id: Optional invoice ID
            
        Returns:
            Dictionary with result
        """
        logger.info(f"Retrying payment with backup method for customer {customer}")
        
        try:
            # Get backup payment methods from customer
            payment_methods = await self.stripe.get_payment_methods(customer)
            
            if not payment_methods or len(payment_methods) <= 1:
                return {
                    'success': False,
                    'message': 'No backup payment method available',
                    'data': {'strategy': 'backup_payment_method'}
                }
            
            # Try backup methods
            for payment_method in payment_methods[1:]:  # Skip first (already tried)
                try:
                    result = await self.stripe.charge_payment_method(
                        customer=customer,
                        payment_method_id=payment_method['id'],
                        amount=amount,
                        invoice_id=invoice_id
                    )
                    
                    if result.get('success', False):
                        return {
                            'success': True,
                            'message': f'Payment recovered with backup method {payment_method["id"]}',
                            'data': {
                                'strategy': 'backup_payment_method',
                                'payment_method_id': payment_method['id'],
                                'payment_intent_id': result.get('payment_intent_id'),
                                'amount': amount
                            }
                        }
                
                except Exception as e:
                    logger.error(f"Error with backup method {payment_method['id']}: {e}")
                    continue
            
            return {
                'success': False,
                'message': 'All backup payment methods failed',
                'data': {'strategy': 'backup_payment_method'}
            }
        
        except Exception as e:
            logger.error(f"Error with backup payment method: {e}")
            return {
                'success': False,
                'message': f'Error: {str(e)}',
                'data': {'strategy': 'backup_payment_method'},
                'error': str(e)
            }
    
    async def send_payment_link(
        self,
        customer: Any,
        amount: float,
        invoice_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Send payment link to customer.
        
        Args:
            customer: Customer ID
            amount: Payment amount
            invoice_id: Optional invoice ID
            
        Returns:
            Dictionary with result
        """
        logger.info(f"Sending payment link for customer {customer}")
        
        try:
            # Create payment link
            payment_link = await self.stripe.create_payment_link(
                customer=customer,
                amount=amount,
                invoice_id=invoice_id
            )
            
            if not payment_link:
                return {
                    'success': False,
                    'message': 'Failed to create payment link',
                    'data': {'strategy': 'payment_link'}
                }
            
            # Send email
            customer_email = await self.stripe.get_customer_email(customer)
            if customer_email:
                await self.email.send_payment_link(
                    to_email=customer_email,
                    payment_link=payment_link['url'],
                    amount=amount
                )
            
            # Send SMS
            customer_phone = await self.stripe.get_customer_phone(customer)
            if customer_phone:
                await self.sms.send_payment_link(
                    to_phone=customer_phone,
                    payment_link=payment_link['url'],
                    amount=amount
                )
            
            return {
                'success': True,
                'message': 'Payment link sent to customer',
                'data': {
                    'strategy': 'payment_link',
                    'payment_link_id': payment_link['id'],
                    'payment_link_url': payment_link['url'],
                    'amount': amount
                }
            }
        
        except Exception as e:
            logger.error(f"Error sending payment link: {e}")
            return {
                'success': False,
                'message': f'Error: {str(e)}',
                'data': {'strategy': 'payment_link'},
                'error': str(e)
            }
    
    async def negotiate_payment_plan(
        self,
        customer: Any,
        amount: float,
        invoice_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Negotiate payment plan with customer.
        
        Args:
            customer: Customer ID
            amount: Payment amount
            invoice_id: Optional invoice ID
            
        Returns:
            Dictionary with result
        """
        logger.info(f"Negotiating payment plan for customer {customer}")
        
        try:
            # Create payment plan (3 installments)
            installments = 3
            installment_amount = amount / installments
            
            # Create payment plan in Stripe
            payment_plan = await self.stripe.create_payment_plan(
                customer=customer,
                total_amount=amount,
                installments=installments,
                invoice_id=invoice_id
            )
            
            if not payment_plan:
                return {
                    'success': False,
                    'message': 'Failed to create payment plan',
                    'data': {'strategy': 'payment_plan'}
                }
            
            # Send email with payment plan details
            customer_email = await self.stripe.get_customer_email(customer)
            if customer_email:
                await self.email.send_payment_plan(
                    to_email=customer_email,
                    payment_plan=payment_plan,
                    total_amount=amount,
                    installment_amount=installment_amount
                )
            
            return {
                'success': True,
                'message': f'Payment plan created: {installments} installments of ${installment_amount:.2f}',
                'data': {
                    'strategy': 'payment_plan',
                    'payment_plan_id': payment_plan['id'],
                    'installments': installments,
                    'installment_amount': installment_amount,
                    'total_amount': amount
                }
            }
        
        except Exception as e:
            logger.error(f"Error negotiating payment plan: {e}")
            return {
                'success': False,
                'message': f'Error: {str(e)}',
                'data': {'strategy': 'payment_plan'},
                'error': str(e)
            }

