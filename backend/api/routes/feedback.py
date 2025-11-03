"""Learning & feedback API endpoints."""
from fastapi import APIRouter, HTTPException
from typing import Dict, Any, List, Optional
from pydantic import BaseModel

from backend.services.learning.system import LearningSystem, Feedback, FeedbackType

router = APIRouter()


class FeedbackRequest(BaseModel):
    """Feedback submission request."""
    feedback_type: str
    model_id: str
    prediction_id: Optional[str] = None
    user_id: Optional[str] = None
    is_correct: Optional[bool] = None
    correct_answer: Optional[Any] = None
    user_rating: Optional[int] = None
    comments: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class FeedbackResponse(BaseModel):
    """Feedback submission response."""
    success: bool
    message: str
    feedback_id: str


@router.post("/submit", response_model=FeedbackResponse)
async def submit_feedback(request: FeedbackRequest) -> FeedbackResponse:
    """
    Submit feedback.
    
    Args:
        request: Feedback request
        
    Returns:
        Feedback submission result
    """
    try:
        # Initialize learning system
        system = LearningSystem()
        
        # Create feedback object
        feedback = Feedback(
            feedback_type=FeedbackType(request.feedback_type),
            model_id=request.model_id,
            prediction_id=request.prediction_id,
            user_id=request.user_id,
            is_correct=request.is_correct,
            correct_answer=request.correct_answer,
            user_rating=request.user_rating,
            comments=request.comments,
            metadata=request.metadata or {}
        )
        
        # Incorporate feedback
        system.incorporate_feedback(feedback)
        
        return FeedbackResponse(
            success=True,
            message="Feedback submitted successfully",
            feedback_id=feedback.timestamp.isoformat()
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/performance/{model_id}")
async def get_model_performance(
    model_id: str,
    days: int = 30
) -> Dict[str, Any]:
    """Get model performance metrics."""
    try:
        system = LearningSystem()
        performance = system.get_model_performance(model_id, days=days)
        return performance
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/statistics")
async def get_feedback_statistics() -> Dict[str, Any]:
    """Get feedback statistics."""
    try:
        system = LearningSystem()
        stats = system.feedback_store.get_statistics()
        return stats
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

