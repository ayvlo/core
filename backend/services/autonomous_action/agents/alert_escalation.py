"""Alert Escalation Agent - Escalates critical alerts."""
from typing import Dict, Any, Optional
import logging

from backend.services.autonomous_action.agents.base_agent import BaseAgent
from backend.services.autonomous_action.integrations.slack_integration import SlackIntegration
from backend.services.autonomous_action.integrations.pagerduty_integration import PagerDutyIntegration

logger = logging.getLogger(__name__)


class AlertEscalationAgent(BaseAgent):
    """Alert Escalation Agent."""
    
    def __init__(self, dry_run: bool = False):
        """Initialize alert escalation agent."""
        super().__init__(dry_run=dry_run)
        self.slack = SlackIntegration(dry_run=dry_run)
        self.pagerduty = PagerDutyIntegration(dry_run=dry_run)
    
    async def execute(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute alert escalation.
        
        Args:
            params: Dictionary with:
                - alert_id: Alert ID
                - severity: Alert severity (low, medium, high, critical)
                - message: Alert message
                - anomaly_id: Associated anomaly ID
                
        Returns:
            Dictionary with execution result
        """
        try:
            alert_id = params.get('alert_id')
            severity = params.get('severity', 'medium')
            message = params.get('message', 'Alert')
            anomaly_id = params.get('anomaly_id')
            
            logger.info(f"Escalating alert {alert_id} with severity {severity}")
            
            escalation_actions = []
            
            # Always send to Slack
            await self.slack.send_alert(
                message=f"{message} (Alert ID: {alert_id})",
                severity=severity
            )
            escalation_actions.append('slack_notification')
            
            # Escalate to PagerDuty if critical
            if severity in ['critical', 'high']:
                incident_key = await self.pagerduty.trigger_incident(
                    summary=f"Critical Alert: {message}",
                    severity=severity,
                    details={
                        'alert_id': alert_id,
                        'anomaly_id': anomaly_id
                    }
                )
                
                if incident_key:
                    escalation_actions.append('pagerduty_incident')
            
            self._update_stats(success=True)
            
            return {
                'success': True,
                'message': f'Alert {alert_id} escalated successfully',
                'data': {
                    'alert_id': alert_id,
                    'severity': severity,
                    'escalation_actions': escalation_actions
                }
            }
        
        except Exception as e:
            logger.error(f"Error in alert escalation: {e}")
            self._update_stats(success=False)
            return {
                'success': False,
                'message': f'Error: {str(e)}',
                'data': {},
                'error': str(e)
            }

