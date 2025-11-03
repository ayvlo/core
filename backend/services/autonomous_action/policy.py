"""Policy Engine - Governance rules for autonomous actions."""
from typing import Dict, List, Any, Optional
import logging
from dataclasses import dataclass
from datetime import datetime

from backend.services.autonomous_action.engine import Recommendation

logger = logging.getLogger(__name__)


@dataclass
class PolicyRule:
    """Policy rule definition."""
    name: str
    condition: callable  # Function that takes recommendation and returns bool
    action: str  # 'allow', 'deny', 'require_approval'
    priority: int = 0  # Higher priority rules checked first
    description: str = ""


class PolicyEngine:
    """Policy engine for governance and compliance."""
    
    def __init__(self):
        """Initialize policy engine."""
        self.rules: List[PolicyRule] = []
        self._initialize_default_rules()
        
        logger.info(f"Initialized PolicyEngine with {len(self.rules)} rules")
    
    def _initialize_default_rules(self):
        """Initialize default governance rules."""
        
        # Rule 1: Deny actions above financial thresholds without approval
        self.add_rule(PolicyRule(
            name="financial_threshold",
            condition=lambda rec: (
                rec.params.get('amount', 0) > 10000 and
                rec.agent_type == 'payment_recovery'
            ),
            action="require_approval",
            priority=10,
            description="Payment recovery actions above $10,000 require approval"
        ))
        
        # Rule 2: Deny high-priority actions in dry-run mode
        self.add_rule(PolicyRule(
            name="critical_dry_run",
            condition=lambda rec: rec.priority == 'critical',
            action="require_approval",
            priority=9,
            description="Critical actions always require approval"
        ))
        
        # Rule 3: Rate limiting for campaign actions
        self.add_rule(PolicyRule(
            name="campaign_rate_limit",
            condition=lambda rec: rec.agent_type == 'campaign_optimization',
            action="allow",
            priority=5,
            description="Campaign optimization allowed with rate limits"
        ))
        
        # Rule 4: Always allow alert escalations
        self.add_rule(PolicyRule(
            name="alert_escalation_always_allow",
            condition=lambda rec: rec.agent_type == 'alert_escalation',
            action="allow",
            priority=8,
            description="Alert escalations always allowed"
        ))
    
    def add_rule(self, rule: PolicyRule):
        """Add a policy rule."""
        self.rules.append(rule)
        # Sort by priority (higher first)
        self.rules.sort(key=lambda r: r.priority, reverse=True)
        logger.info(f"Added policy rule: {rule.name}")
    
    def remove_rule(self, rule_name: str):
        """Remove a policy rule by name."""
        self.rules = [r for r in self.rules if r.name != rule_name]
        logger.info(f"Removed policy rule: {rule_name}")
    
    def is_allowed(self, recommendation: Recommendation) -> Dict[str, Any]:
        """
        Check if action is allowed by policies.
        
        Args:
            recommendation: Recommendation to check
            
        Returns:
            Dictionary with 'allowed' boolean and 'reason' string
        """
        # Check rules in priority order
        for rule in self.rules:
            try:
                if rule.condition(recommendation):
                    if rule.action == 'deny':
                        return {
                            'allowed': False,
                            'reason': f"Policy violation: {rule.name}",
                            'rule': rule.name
                        }
                    elif rule.action == 'require_approval':
                        return {
                            'allowed': True,
                            'requires_approval': True,
                            'reason': f"Requires approval: {rule.description}",
                            'rule': rule.name
                        }
                    elif rule.action == 'allow':
                        return {
                            'allowed': True,
                            'requires_approval': False,
                            'reason': f"Allowed by rule: {rule.name}",
                            'rule': rule.name
                        }
            except Exception as e:
                logger.error(f"Error evaluating rule {rule.name}: {e}")
                continue
        
        # Default: allow with approval if high priority
        if recommendation.priority in ['high', 'critical']:
            return {
                'allowed': True,
                'requires_approval': True,
                'reason': 'High priority action requires approval'
            }
        
        # Default: allow
        return {
            'allowed': True,
            'requires_approval': False,
            'reason': 'No policy restrictions'
        }
    
    def check_approval_required(
        self,
        recommendation: Recommendation
    ) -> Dict[str, Any]:
        """
        Check if approval is required (without blocking).
        
        Args:
            recommendation: Recommendation to check
            
        Returns:
            Dictionary with 'requires_approval' boolean
        """
        policy_check = self.is_allowed(recommendation)
        return {
            'requires_approval': policy_check.get('requires_approval', False),
            'reason': policy_check.get('reason', '')
        }

