"""Example usage of autonomous action engine."""
import logging
import asyncio
from datetime import datetime

from autonomous_action.engine import AutonomousActionEngine, Recommendation

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def example_payment_recovery():
    """Example: Payment recovery agent."""
    logger.info("=" * 60)
    logger.info("Example 1: Payment Recovery")
    logger.info("=" * 60)
    
    # Initialize engine
    engine = AutonomousActionEngine(dry_run=True)
    
    # Create recommendation
    recommendation = Recommendation(
        agent_type='payment_recovery',
        params={
            'customer': 'cus_123456',
            'amount': 100.00,
            'invoice_id': 'inv_123',
            'reason': 'payment_failed'
        },
        priority='medium',
        anomaly_id='anom_123'
    )
    
    # Execute action
    result = await engine.execute_action(recommendation)
    
    logger.info(f"\nResult: {result.success}")
    logger.info(f"Status: {result.status.value if hasattr(result.status, 'value') else result.status}")
    logger.info(f"Message: {result.message}")
    logger.info(f"Execution time: {result.execution_time:.2f}s")


async def example_churn_prevention():
    """Example: Churn prevention agent."""
    logger.info("=" * 60)
    logger.info("Example 2: Churn Prevention")
    logger.info("=" * 60)
    
    engine = AutonomousActionEngine(dry_run=True)
    
    recommendation = Recommendation(
        agent_type='churn_prevention',
        params={
            'customer': 'cus_789',
            'churn_score': 0.85,
            'reason': 'high_churn_risk',
            'customer_email': 'customer@example.com'
        },
        priority='high'
    )
    
    result = await engine.execute_action(recommendation)
    
    logger.info(f"\nResult: {result.success}")
    logger.info(f"Message: {result.message}")


async def example_alert_escalation():
    """Example: Alert escalation agent."""
    logger.info("=" * 60)
    logger.info("Example 3: Alert Escalation")
    logger.info("=" * 60)
    
    engine = AutonomousActionEngine(dry_run=True)
    
    recommendation = Recommendation(
        agent_type='alert_escalation',
        params={
            'alert_id': 'alert_456',
            'severity': 'critical',
            'message': 'Critical anomaly detected: MRR dropped 50%',
            'anomaly_id': 'anom_456'
        },
        priority='critical'
    )
    
    result = await engine.execute_action(recommendation)
    
    logger.info(f"\nResult: {result.success}")
    logger.info(f"Message: {result.message}")
    logger.info(f"Data: {result.data}")


async def example_policy_enforcement():
    """Example: Policy enforcement."""
    logger.info("=" * 60)
    logger.info("Example 4: Policy Enforcement")
    logger.info("=" * 60)
    
    engine = AutonomousActionEngine(dry_run=True)
    
    # Try action above financial threshold (should require approval)
    recommendation = Recommendation(
        agent_type='payment_recovery',
        params={
            'customer': 'cus_999',
            'amount': 15000.00  # Above $10K threshold
        },
        priority='medium'
    )
    
    result = await engine.execute_action(recommendation)
    
    logger.info(f"\nResult: {result.success}")
    logger.info(f"Status: {result.status.value if hasattr(result.status, 'value') else result.status}")
    logger.info(f"Message: {result.message}")


async def example_audit_trail():
    """Example: Audit trail."""
    logger.info("=" * 60)
    logger.info("Example 5: Audit Trail")
    logger.info("=" * 60)
    
    engine = AutonomousActionEngine(dry_run=True)
    
    # Execute some actions
    recommendation1 = Recommendation(
        agent_type='payment_recovery',
        params={'customer': 'cus_111', 'amount': 50.00},
        priority='low'
    )
    
    result1 = await engine.execute_action(recommendation1)
    
    # Get audit history
    history = engine.get_action_history(limit=10)
    
    logger.info(f"\nAudit History ({len(history)} records):")
    for record in history[:5]:
        logger.info(
            f"  {record['timestamp']}: "
            f"{record['agent_type']} - "
            f"{'SUCCESS' if record['success'] else 'FAILED'}"
        )
    
    # Get statistics
    stats = engine.audit_trail.get_statistics()
    logger.info(f"\nStatistics:")
    logger.info(f"  Total actions: {stats.get('total_actions', 0)}")
    logger.info(f"  Success rate: {stats.get('success_rate', 0):.2%}")
    logger.info(f"  By agent type: {stats.get('by_agent_type', {})}")


async def main():
    """Run all examples."""
    await example_payment_recovery()
    print("\n")
    
    await example_churn_prevention()
    print("\n")
    
    await example_alert_escalation()
    print("\n")
    
    await example_policy_enforcement()
    print("\n")
    
    await example_audit_trail()


if __name__ == "__main__":
    asyncio.run(main())

