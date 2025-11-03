"""Churn Prevention Agent - Prevents customer churn."""
from typing import Dict, Any, Optional
import logging

from backend.services.autonomous_action.agents.base_agent import BaseAgent
from backend.services.autonomous_action.integrations.email_integration import EmailIntegration
from backend.services.autonomous_action.integrations.slack_integration import SlackIntegration

logger = logging.getLogger(__name__)


class ChurnPreventionAgent(BaseAgent):
    """Churn Prevention Agent."""
    
    def __init__(self, dry_run: bool = False):
        """Initialize churn prevention agent."""
        super().__init__(dry_run=dry_run)
        self.email = EmailIntegration(dry_run=dry_run)
        self.slack = SlackIntegration(dry_run=dry_run)
    
    async def execute(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute churn prevention action.
        
        Args:
            params: Dictionary with:
                - customer: Customer ID
                - churn_score: Churn risk score
                - reason: Reason for churn risk
                - recommended_action: Recommended action
                
        Returns:
            Dictionary with execution result
        """
        try:
            customer = params.get('customer')
            churn_score = params.get('churn_score', 0)
            reason = params.get('reason', 'high_churn_risk')
            
            logger.info(f"Executing churn prevention for customer {customer} (score: {churn_score})")
            
            # Determine action based on churn score and reason
            actions = []
            
            # Send retention email
            customer_email = params.get('customer_email')
            if customer_email:
                await self.email.send_retention_offer(
                    to_email=customer_email,
                    discount=0.1 if churn_score > 0.8 else 0.05
                )
                actions.append('retention_email_sent')
            
            # Alert team
            await self.slack.send_alert(
                message=f"High churn risk: Customer {customer} (score: {churn_score:.2f}) - {reason}",
                severity="high"
            )
            actions.append('team_alerted')
            
            self._update_stats(success=True)
            
            return {
                'success': True,
                'message': f'Churn prevention actions executed: {", ".join(actions)}',
                'data': {
                    'customer': customer,
                    'churn_score': churn_score,
                    'actions_taken': actions
                }
            }
        
        except Exception as e:
            logger.error(f"Error in churn prevention: {e}")
            self._update_stats(success=False)
            return {
                'success': False,
                'message': f'Error: {str(e)}',
                'data': {},
                'error': str(e)
            }

