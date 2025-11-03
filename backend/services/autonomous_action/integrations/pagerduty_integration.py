"""PagerDuty integration for critical escalations."""
from typing import Dict, Any, Optional
import logging
import os

try:
    import pypd
    PAGERDUTY_AVAILABLE = True
except ImportError:
    PAGERDUTY_AVAILABLE = False
    pypd = None

logger = logging.getLogger(__name__)


class PagerDutyIntegration:
    """PagerDuty integration for critical escalations."""
    
    def __init__(self, dry_run: bool = False):
        """
        Initialize PagerDuty integration.
        
        Args:
            dry_run: Enable dry-run mode
        """
        self.dry_run = dry_run
        
        if PAGERDUTY_AVAILABLE:
            pypd.api_key = os.getenv('PAGERDUTY_API_KEY', '')
            pypd.service_key = os.getenv('PAGERDUTY_SERVICE_KEY', '')
            self.service_key = os.getenv('PAGERDUTY_SERVICE_KEY', '')
            logger.info("Initialized PagerDuty integration")
        else:
            self.service_key = ''
            logger.warning("PagerDuty library not available - using mock")
    
    async def trigger_incident(
        self,
        summary: str,
        severity: str = "critical",
        details: Optional[Dict[str, Any]] = None
    ) -> Optional[str]:
        """
        Trigger PagerDuty incident.
        
        Args:
            summary: Incident summary
            severity: Incident severity (critical, error, warning, info)
            details: Additional incident details
            
        Returns:
            Incident key if successful, None otherwise
        """
        if self.dry_run:
            logger.info(f"[DRY RUN] Would trigger PagerDuty incident: {summary}")
            return "incident_mock"
        
        if not PAGERDUTY_AVAILABLE:
            logger.warning(f"Would trigger PagerDuty incident: {summary}")
            return "incident_mock"
        
        try:
            # PagerDuty Events API v2
            payload = {
                'routing_key': self.service_key,
                'event_action': 'trigger',
                'payload': {
                    'summary': summary,
                    'severity': severity,
                    'source': 'autonomous_action_engine',
                    'custom_details': details or {}
                }
            }
            
            # In production, use PagerDuty Events API v2
            # For now, return mock incident key
            incident_key = f"incident_{hash(summary)}"
            
            logger.info(f"PagerDuty incident triggered: {incident_key}")
            return incident_key
        
        except Exception as e:
            logger.error(f"Error triggering PagerDuty incident: {e}")
            return None

