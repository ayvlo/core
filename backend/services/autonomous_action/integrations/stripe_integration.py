"""Stripe API integration for payment operations."""
from typing import Dict, Any, Optional, List
import logging
import os

# Note: Import stripe only when needed to avoid errors if not installed
try:
    import stripe
    STRIPE_AVAILABLE = True
except ImportError:
    STRIPE_AVAILABLE = False
    stripe = None

logger = logging.getLogger(__name__)


class StripeIntegration:
    """Stripe API integration."""
    
    def __init__(self, dry_run: bool = False):
        """
        Initialize Stripe integration.
        
        Args:
            dry_run: Enable dry-run mode
        """
        self.dry_run = dry_run
        
        if STRIPE_AVAILABLE:
            # Initialize Stripe API key from environment
            stripe.api_key = os.getenv('STRIPE_API_KEY', 'sk_test_dummy')
            logger.info("Initialized Stripe integration")
        else:
            logger.warning("Stripe library not available - using mock")
    
    async def get_customer(self, customer_id: str) -> Optional[Dict[str, Any]]:
        """Get customer from Stripe."""
        if self.dry_run:
            return {
                'id': customer_id,
                'email': f'{customer_id}@example.com',
                'metadata': {}
            }
        
        if not STRIPE_AVAILABLE:
            return {'id': customer_id, 'email': f'{customer_id}@example.com'}
        
        try:
            customer = stripe.Customer.retrieve(customer_id)
            return customer.to_dict() if hasattr(customer, 'to_dict') else dict(customer)
        except Exception as e:
            logger.error(f"Error getting customer from Stripe: {e}")
            return None
    
    async def retry_payment(
        self,
        customer: str,
        amount: float,
        invoice_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Retry payment for customer."""
        if self.dry_run:
            logger.info(f"[DRY RUN] Would retry payment: customer={customer}, amount={amount}")
            return {'success': True, 'payment_intent_id': 'pi_mock'}
        
        if not STRIPE_AVAILABLE:
            return {'success': True, 'payment_intent_id': 'pi_mock'}
        
        try:
            # Create payment intent
            intent = stripe.PaymentIntent.create(
                amount=int(amount * 100),  # Convert to cents
                currency='usd',
                customer=customer,
                payment_method_types=['card'],
                invoice=invoice_id
            )
            
            # Confirm payment
            confirmed = stripe.PaymentIntent.confirm(intent.id)
            
            if confirmed.status == 'succeeded':
                return {
                    'success': True,
                    'payment_intent_id': confirmed.id,
                    'message': 'Payment successful'
                }
            else:
                return {
                    'success': False,
                    'message': f'Payment status: {confirmed.status}',
                    'payment_intent_id': confirmed.id
                }
        
        except Exception as e:
            logger.error(f"Error retrying payment: {e}")
            return {'success': False, 'message': str(e)}
    
    async def get_payment_methods(self, customer: str) -> List[Dict[str, Any]]:
        """Get payment methods for customer."""
        if self.dry_run:
            return [
                {'id': 'pm_mock_1', 'type': 'card'},
                {'id': 'pm_mock_2', 'type': 'card'}
            ]
        
        if not STRIPE_AVAILABLE:
            return [{'id': 'pm_mock', 'type': 'card'}]
        
        try:
            methods = stripe.PaymentMethod.list(customer=customer, type='card')
            return [method.to_dict() if hasattr(method, 'to_dict') else dict(method) for method in methods.data]
        except Exception as e:
            logger.error(f"Error getting payment methods: {e}")
            return []
    
    async def charge_payment_method(
        self,
        customer: str,
        payment_method_id: str,
        amount: float,
        invoice_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Charge a specific payment method."""
        if self.dry_run:
            logger.info(f"[DRY RUN] Would charge payment method: {payment_method_id}, amount={amount}")
            return {'success': True, 'payment_intent_id': 'pi_mock'}
        
        if not STRIPE_AVAILABLE:
            return {'success': True, 'payment_intent_id': 'pi_mock'}
        
        try:
            intent = stripe.PaymentIntent.create(
                amount=int(amount * 100),
                currency='usd',
                customer=customer,
                payment_method=payment_method_id,
                confirm=True,
                invoice=invoice_id
            )
            
            if intent.status == 'succeeded':
                return {
                    'success': True,
                    'payment_intent_id': intent.id
                }
            else:
                return {
                    'success': False,
                    'message': f'Payment status: {intent.status}'
                }
        
        except Exception as e:
            logger.error(f"Error charging payment method: {e}")
            return {'success': False, 'message': str(e)}
    
    async def create_payment_link(
        self,
        customer: str,
        amount: float,
        invoice_id: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """Create payment link for customer."""
        if self.dry_run:
            logger.info(f"[DRY RUN] Would create payment link: customer={customer}, amount={amount}")
            return {'id': 'pl_mock', 'url': 'https://pay.stripe.com/mock'}
        
        if not STRIPE_AVAILABLE:
            return {'id': 'pl_mock', 'url': 'https://pay.stripe.com/mock'}
        
        try:
            # Create checkout session
            session = stripe.checkout.Session.create(
                customer=customer,
                payment_method_types=['card'],
                line_items=[{
                    'price_data': {
                        'currency': 'usd',
                        'product_data': {'name': 'Payment'},
                        'unit_amount': int(amount * 100),
                    },
                    'quantity': 1,
                }],
                mode='payment',
                success_url='https://example.com/success',
                cancel_url='https://example.com/cancel',
                invoice=invoice_id
            )
            
            return {
                'id': session.id,
                'url': session.url
            }
        
        except Exception as e:
            logger.error(f"Error creating payment link: {e}")
            return None
    
    async def create_payment_plan(
        self,
        customer: str,
        total_amount: float,
        installments: int,
        invoice_id: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """Create payment plan with installments."""
        if self.dry_run:
            logger.info(f"[DRY RUN] Would create payment plan: {installments} installments")
            return {'id': 'plan_mock', 'installments': installments}
        
        if not STRIPE_AVAILABLE:
            return {'id': 'plan_mock', 'installments': installments}
        
        try:
            # Create payment plan using Stripe subscriptions or custom logic
            # This is a simplified version
            plan = {
                'id': f'plan_{customer}_{int(total_amount)}',
                'customer': customer,
                'total_amount': total_amount,
                'installments': installments,
                'installment_amount': total_amount / installments,
                'invoice_id': invoice_id
            }
            
            return plan
        
        except Exception as e:
            logger.error(f"Error creating payment plan: {e}")
            return None
    
    async def get_customer_email(self, customer: str) -> Optional[str]:
        """Get customer email."""
        customer_data = await self.get_customer(customer)
        return customer_data.get('email') if customer_data else None
    
    async def get_customer_phone(self, customer: str) -> Optional[str]:
        """Get customer phone number."""
        customer_data = await self.get_customer(customer)
        return customer_data.get('phone') if customer_data else None

