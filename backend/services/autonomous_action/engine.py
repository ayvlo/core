"""Autonomous Action Engine - Executes actions autonomously."""
from typing import Dict, List, Any, Optional, Tuple
import logging
import asyncio
from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from backend.services.autonomous_action.agents.payment_recovery import PaymentRecoveryAgent
from backend.services.autonomous_action.agents.churn_prevention import ChurnPreventionAgent
from backend.services.autonomous_action.agents.campaign_optimization import CampaignOptimizationAgent
from backend.services.autonomous_action.agents.alert_escalation import AlertEscalationAgent
from backend.services.autonomous_action.policy import PolicyEngine
from backend.services.autonomous_action.audit import AuditTrail
from backend.services.autonomous_action.transaction import TransactionManager

logger = logging.getLogger(__name__)


class ActionStatus(Enum):
    """Status of action execution."""
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXECUTING = "executing"
    SUCCESS = "success"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"
    REQUIRES_APPROVAL = "requires_approval"


@dataclass
class Recommendation:
    """Recommendation for autonomous action."""
    agent_type: str
    params: Dict[str, Any]
    priority: str = "medium"  # low, medium, high, critical
    requires_approval: bool = False
    user_id: Optional[str] = None
    anomaly_id: Optional[str] = None
    causal_explanation_id: Optional[str] = None
    created_at: datetime = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.utcnow()


@dataclass
class ActionResult:
    """Result of action execution."""
    success: bool
    status: ActionStatus
    message: str
    data: Dict[str, Any]
    execution_time: float
    transaction_id: Optional[str] = None
    rolled_back: bool = False
    error: Optional[str] = None


class AutonomousActionEngine:
    """
    Autonomous Action Engine - Executes actions autonomously.
    
    The system that actually DOES things, not just reports.
    """
    
    def __init__(
        self,
        enable_auto_approval: bool = True,
        require_approval_for: Optional[List[str]] = None,
        dry_run: bool = False
    ):
        """
        Initialize autonomous action engine.
        
        Args:
            enable_auto_approval: Enable automatic approval for low-risk actions
            require_approval_for: List of action types that always require approval
            dry_run: Enable dry-run mode (no actual actions executed)
        """
        # Initialize agents
        self.agents = {
            'payment_recovery': PaymentRecoveryAgent(dry_run=dry_run),
            'churn_prevention': ChurnPreventionAgent(dry_run=dry_run),
            'campaign_optimization': CampaignOptimizationAgent(dry_run=dry_run),
            'alert_escalation': AlertEscalationAgent(dry_run=dry_run)
        }
        
        # Policy engine for governance
        self.policy_engine = PolicyEngine()
        
        # Audit trail for compliance
        self.audit_trail = AuditTrail()
        
        # Transaction manager
        self.transaction_manager = TransactionManager()
        
        # Configuration
        self.enable_auto_approval = enable_auto_approval
        self.require_approval_for = require_approval_for or []
        self.dry_run = dry_run
        
        if dry_run:
            logger.warning("DRY RUN MODE ENABLED - No actual actions will be executed")
        
        logger.info("Initialized AutonomousActionEngine with 4 agent types")
    
    async def execute_action(
        self,
        recommendation: Recommendation
    ) -> ActionResult:
        """
        Execute an action autonomously.
        
        Args:
            recommendation: Recommendation for action
            
        Returns:
            ActionResult with execution results
        """
        start_time = datetime.utcnow()
        
        logger.info(
            f"Executing action: {recommendation.agent_type} "
            f"(priority: {recommendation.priority})"
        )
        
        # Check governance policies
        policy_check = self.policy_engine.is_allowed(recommendation)
        
        if not policy_check['allowed']:
            reason = policy_check.get('reason', 'Policy violation')
            logger.warning(f"Action rejected by policy: {reason}")
            
            # Log rejection
            self.audit_trail.log(
                action=recommendation,
                result=ActionResult(
                    success=False,
                    status=ActionStatus.REJECTED,
                    message=f"Rejected: {reason}",
                    data={},
                    execution_time=0.0
                )
            )
            
            return ActionResult(
                success=False,
                status=ActionStatus.REJECTED,
                message=reason,
                data={'policy_check': policy_check},
                execution_time=(datetime.utcnow() - start_time).total_seconds()
            )
        
        # Check if approval is required
        if self._requires_approval(recommendation):
            logger.info("Action requires human approval")
            
            # Request approval
            approval_result = await self._request_approval(recommendation)
            
            if not approval_result.get('approved', False):
                return ActionResult(
                    success=False,
                    status=ActionStatus.REQUIRES_APPROVAL,
                    message="Action requires approval but was not approved",
                    data={'approval_result': approval_result},
                    execution_time=(datetime.utcnow() - start_time).total_seconds()
                )
        
        # Execute with transaction management
        transaction = await self.transaction_manager.begin_transaction()
        
        try:
            # Get appropriate agent
            agent = self.agents.get(recommendation.agent_type)
            
            if not agent:
                raise ValueError(f"Unknown agent type: {recommendation.agent_type}")
            
            # Execute action
            logger.info(f"Executing {recommendation.agent_type} with agent")
            
            result = await agent.execute(recommendation.params)
            
            # Check if execution was successful
            if result.get('success', False):
                # Commit transaction
                await self.transaction_manager.commit_transaction(transaction)
                
                execution_time = (datetime.utcnow() - start_time).total_seconds()
                
                action_result = ActionResult(
                    success=True,
                    status=ActionStatus.SUCCESS,
                    message=result.get('message', 'Action executed successfully'),
                    data=result.get('data', {}),
                    execution_time=execution_time,
                    transaction_id=transaction.get('id')
                )
                
                # Log success
                self.audit_trail.log(recommendation, action_result)
                
                logger.info(
                    f"Action executed successfully in {execution_time:.2f}s: "
                    f"{action_result.message}"
                )
                
                return action_result
            else:
                # Execution failed - rollback
                await self.transaction_manager.rollback_transaction(transaction)
                
                execution_time = (datetime.utcnow() - start_time).total_seconds()
                
                action_result = ActionResult(
                    success=False,
                    status=ActionStatus.FAILED,
                    message=result.get('message', 'Action execution failed'),
                    data=result.get('data', {}),
                    execution_time=execution_time,
                    transaction_id=transaction.get('id'),
                    error=result.get('error')
                )
                
                # Log failure
                self.audit_trail.log(recommendation, action_result)
                
                logger.error(f"Action execution failed: {action_result.message}")
                
                return action_result
        
        except Exception as e:
            # Exception occurred - rollback
            await self.transaction_manager.rollback_transaction(transaction)
            
            execution_time = (datetime.utcnow() - start_time).total_seconds()
            
            error_msg = str(e)
            logger.error(f"Exception during action execution: {error_msg}", exc_info=True)
            
            action_result = ActionResult(
                success=False,
                status=ActionStatus.FAILED,
                message=f"Exception: {error_msg}",
                data={},
                execution_time=execution_time,
                transaction_id=transaction.get('id'),
                rolled_back=True,
                error=error_msg
            )
            
            # Log exception
            self.audit_trail.log(recommendation, action_result)
            
            return action_result
    
    def _requires_approval(self, recommendation: Recommendation) -> bool:
        """Check if action requires approval."""
        # Explicit flag
        if recommendation.requires_approval:
            return True
        
        # High priority actions always require approval
        if recommendation.priority in ['high', 'critical']:
            return True
        
        # Agent type in require_approval_for list
        if recommendation.agent_type in self.require_approval_for:
            return True
        
        # Check policy engine
        policy_check = self.policy_engine.check_approval_required(recommendation)
        if policy_check.get('requires_approval', False):
            return True
        
        return False
    
    async def _request_approval(
        self,
        recommendation: Recommendation
    ) -> Dict[str, Any]:
        """
        Request human approval for action.
        
        In production, this would:
        - Send notification to approvers
        - Wait for approval response
        - Return approval status
        
        For now, returns auto-approval based on configuration.
        """
        from backend.services.autonomous_action.integrations.slack_integration import SlackIntegration
        
        approval_request_id = f"approval_{recommendation.created_at.timestamp()}"
        
        if self.enable_auto_approval and recommendation.priority != 'critical':
            logger.info("Auto-approving action (auto-approval enabled)")
            return {'approved': True, 'method': 'auto_approval'}
        else:
            # Send approval notification
            slack = SlackIntegration(dry_run=self.dry_run)
            
            approval_message = (
                f"🔐 Action requires approval\n"
                f"Type: {recommendation.agent_type}\n"
                f"Priority: {recommendation.priority}\n"
                f"Params: {recommendation.params}\n"
                f"Request ID: {approval_request_id}"
            )
            
            slack.send_alert(
                message=approval_message,
                channel="#approvals",
                severity="high"
            )
            
            logger.info(f"Action pending human approval: {approval_request_id}")
            
            # In production, would wait for approval response
            # For now, return pending status
            return {
                'approved': False,
                'method': 'manual',
                'approval_request_id': approval_request_id,
                'status': 'pending',
                'message': 'Awaiting human approval'
            }
    
    def get_action_history(
        self,
        agent_type: Optional[str] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Get action execution history.
        
        Args:
            agent_type: Filter by agent type
            limit: Maximum number of records
            
        Returns:
            List of action history records
        """
        return self.audit_trail.get_history(
            agent_type=agent_type,
            limit=limit
        )
    
    def get_agent_status(self) -> Dict[str, Dict[str, Any]]:
        """Get status of all agents."""
        status = {}
        
        for agent_type, agent in self.agents.items():
            status[agent_type] = {
                'active': True,
                'dry_run': self.dry_run,
                'stats': agent.get_stats() if hasattr(agent, 'get_stats') else {}
            }
        
        return status

