"""Autonomous action API endpoints."""
from fastapi import APIRouter, HTTPException
from typing import Dict, Any, List, Optional
from pydantic import BaseModel

from backend.services.autonomous_action.engine import AutonomousActionEngine, Recommendation, ActionResult

router = APIRouter()


class ActionRequest(BaseModel):
    """Request for autonomous action."""
    agent_type: str  # payment_recovery, churn_prevention, etc.
    params: Dict[str, Any]
    priority: str = "medium"
    requires_approval: bool = False


class ActionResponse(BaseModel):
    """Response from action execution."""
    success: bool
    status: str
    message: str
    data: Dict[str, Any]
    execution_time: float


@router.post("/execute", response_model=ActionResponse)
async def execute_action(request: ActionRequest) -> ActionResponse:
    """
    Execute autonomous action.
    
    Args:
        request: Action request
        
    Returns:
        Action execution result
    """
    try:
        # Initialize engine
        engine = AutonomousActionEngine(dry_run=False)
        
        # Create recommendation
        recommendation = Recommendation(
            agent_type=request.agent_type,
            params=request.params,
            priority=request.priority,
            requires_approval=request.requires_approval
        )
        
        # Execute action
        result = await engine.execute_action(recommendation)
        
        return ActionResponse(
            success=result.success,
            status=result.status.value if hasattr(result.status, 'value') else str(result.status),
            message=result.message,
            data=result.data,
            execution_time=result.execution_time
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/history")
async def get_action_history(
    agent_type: Optional[str] = None,
    limit: int = 100
) -> List[Dict[str, Any]]:
    """Get action execution history."""
    try:
        engine = AutonomousActionEngine()
        history = engine.get_action_history(agent_type=agent_type, limit=limit)
        return history
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/agent-status")
async def get_agent_status() -> Dict[str, Any]:
    """Get status of all agents."""
    try:
        engine = AutonomousActionEngine()
        status = engine.get_agent_status()
        return status
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

