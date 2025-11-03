"""Model Registry - MLflow integration for model versioning."""
from typing import Dict, List, Any, Optional
import logging
import os
from datetime import datetime

try:
    import mlflow
    import mlflow.sklearn
    import mlflow.tensorflow
    MLFLOW_AVAILABLE = True
except ImportError:
    MLFLOW_AVAILABLE = False
    mlflow = None

logger = logging.getLogger(__name__)


class ModelRegistry:
    """
    Model Registry using MLflow.
    
    Manages model versioning, tracking, and deployment.
    """
    
    def __init__(
        self,
        enable_mlflow: bool = True,
        tracking_uri: Optional[str] = None
    ):
        """
        Initialize model registry.
        
        Args:
            enable_mlflow: Enable MLflow tracking
            tracking_uri: MLflow tracking URI (defaults to local file store)
        """
        self.enable_mlflow = enable_mlflow and MLFLOW_AVAILABLE
        
        if self.enable_mlflow:
            # Initialize MLflow
            if tracking_uri:
                mlflow.set_tracking_uri(tracking_uri)
            else:
                # Use local file store
                mlflow.set_tracking_uri("file://./mlruns")
            
            logger.info(f"Initialized MLflow tracking at {mlflow.get_tracking_uri()}")
        else:
            logger.warning("MLflow not available - using mock registry")
        
        # In-memory registry (fallback)
        self.model_registry: Dict[str, Dict[str, Any]] = {}
    
    def register_model(
        self,
        model_name: str,
        model: Any,
        metrics: Optional[Dict[str, float]] = None,
        tags: Optional[Dict[str, str]] = None
    ) -> str:
        """
        Register a new model version.
        
        Args:
            model_name: Model name
            model: Model object to register
            metrics: Model metrics
            tags: Model tags
            
        Returns:
            Model version string
        """
        if self.enable_mlflow:
            try:
                # Start MLflow run
                with mlflow.start_run():
                    # Log metrics
                    if metrics:
                        for key, value in metrics.items():
                            mlflow.log_metric(key, value)
                    
                    # Log tags
                    if tags:
                        mlflow.set_tags(tags)
                    
                    # Log model based on type
                    if hasattr(model, 'predict'):  # scikit-learn
                        mlflow.sklearn.log_model(model, "model")
                    elif hasattr(model, '__class__'):
                        # Try to detect model type
                        model_type = type(model).__module__
                        if 'sklearn' in model_type:
                            mlflow.sklearn.log_model(model, "model")
                        elif 'tensorflow' in model_type or 'keras' in model_type:
                            mlflow.tensorflow.log_model(model, "model")
                        else:
                            # Generic model logging
                            mlflow.pyfunc.log_model("model", python_model=model)
                    
                    # Register model
                    model_uri = f"runs:/{mlflow.active_run().info.run_id}/model"
                    mv = mlflow.register_model(model_uri, model_name)
                    
                    version = mv.version
                    logger.info(f"Registered model {model_name} version {version}")
                    
                    return version
            
            except Exception as e:
                logger.error(f"Error registering model in MLflow: {e}")
        
        # Fallback: in-memory registry
        version = str(len(self.model_registry.get(model_name, {})) + 1)
        
        if model_name not in self.model_registry:
            self.model_registry[model_name] = {}
        
        self.model_registry[model_name][version] = {
            'model': model,
            'metrics': metrics or {},
            'tags': tags or {},
            'registered_at': str(datetime.utcnow())
        }
        
        logger.info(f"Registered model {model_name} version {version} (in-memory)")
        
        return version
    
    def get_model(
        self,
        model_name: str,
        version: Optional[str] = None
    ) -> Optional[Any]:
        """
        Get model from registry.
        
        Args:
            model_name: Model name
            version: Model version (defaults to latest)
            
        Returns:
            Model object or None
        """
        if self.enable_mlflow:
            try:
                if version:
                    model_uri = f"models:/{model_name}/{version}"
                else:
                    model_uri = f"models:/{model_name}/latest"
                
                model = mlflow.pyfunc.load_model(model_uri)
                return model
            
            except Exception as e:
                logger.error(f"Error loading model from MLflow: {e}")
        
        # Fallback: in-memory registry
        if model_name not in self.model_registry:
            return None
        
        if version:
            return self.model_registry[model_name].get(version, {}).get('model')
        else:
            # Return latest version
            versions = sorted(self.model_registry[model_name].keys(), reverse=True)
            if versions:
                return self.model_registry[model_name][versions[0]].get('model')
        
        return None
    
    def list_models(self) -> List[str]:
        """List all registered models."""
        if self.enable_mlflow:
            try:
                client = mlflow.tracking.MlflowClient()
                models = client.search_registered_models()
                return [model.name for model in models]
            except Exception as e:
                logger.error(f"Error listing models from MLflow: {e}")
        
        # Fallback
        return list(self.model_registry.keys())
    
    def list_versions(self, model_name: str) -> List[str]:
        """List all versions of a model."""
        if self.enable_mlflow:
            try:
                client = mlflow.tracking.MlflowClient()
                versions = client.search_model_versions(f"name='{model_name}'")
                return [v.version for v in versions]
            except Exception as e:
                logger.error(f"Error listing versions from MLflow: {e}")
        
        # Fallback
        if model_name in self.model_registry:
            return list(self.model_registry[model_name].keys())
        
        return []

