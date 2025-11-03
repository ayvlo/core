"""Causal inference API endpoints."""
from fastapi import APIRouter, HTTPException
from typing import Dict, Any, List, Optional
from pydantic import BaseModel
import pandas as pd

from backend.services.causal_inference.engine import CausalInferenceEngine, CausalExplanation
from backend.services.causal_inference.integration import AnomalyCausalAnalyzer
from backend.services.anomaly_detection.engine import AnomalyResult

router = APIRouter()


class CausalAnalysisRequest(BaseModel):
    """Request for causal analysis."""
    anomaly: Dict[str, Any]
    context_data: List[Dict[str, Any]]
    treatment_variables: Optional[List[str]] = None


class CausalExplanationResponse(BaseModel):
    """Response from causal inference."""
    explanation: str
    causal_factors: List[Dict[str, Any]]
    causal_effects: Dict[str, float]
    confidence_intervals: Dict[str, tuple]
    confounders: List[str]
    counterfactuals: List[Dict[str, Any]]
    method_used: str


@router.post("/explain", response_model=CausalExplanationResponse)
async def explain_anomaly(request: CausalAnalysisRequest) -> CausalExplanationResponse:
    """
    Explain anomaly using causal inference.
    
    Args:
        request: Causal analysis request
        
    Returns:
        Causal explanation
    """
    try:
        # Convert context data to DataFrame
        context_df = pd.DataFrame(request.context_data)
        
        # Create anomaly result object
        anomaly = AnomalyResult(
            is_anomaly=request.anomaly.get("is_anomaly", True),
            confidence=request.anomaly.get("confidence", 0.0),
            severity=request.anomaly.get("severity", "medium"),
            metric_value=request.anomaly.get("metric_value", 0.0),
            metric_name=request.anomaly.get("metric_name", "value"),
            timestamp=request.anomaly.get("timestamp"),
            model_votes={},
            model_confidences={}
        )
        
        # Initialize analyzer
        analyzer = AnomalyCausalAnalyzer()
        
        # Analyze anomaly
        explanation = analyzer.analyze_anomaly(
            anomaly=anomaly,
            context_data=context_df,
            treatment_variables=request.treatment_variables
        )
        
        return CausalExplanationResponse(
            explanation=explanation.explanation,
            causal_factors=explanation.causal_factors,
            causal_effects=explanation.causal_effects,
            confidence_intervals={
                k: (v[0], v[1]) if isinstance(v, tuple) else (v - v*0.1, v + v*0.1)
                for k, v in explanation.confidence_intervals.items()
            },
            confounders=explanation.confounders,
            counterfactuals=explanation.counterfactuals,
            method_used=explanation.method_used
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/discover-graph")
async def discover_causal_graph(
    data: List[Dict[str, Any]],
    method: str = "pc_algorithm"
) -> Dict[str, Any]:
    """Discover causal graph from data."""
    try:
        df = pd.DataFrame(data)
        engine = CausalInferenceEngine()
        
        graph = engine.discover_causal_structure(df, method=method)
        
        return graph
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

