"""Data validation with Great Expectations."""
from typing import Dict, Any, Optional
import logging
from great_expectations import DataContext
from great_expectations.core import ExpectationSuite
from great_expectations.dataset import PandasDataset
import pandas as pd

logger = logging.getLogger(__name__)


class DataValidator:
    """Data validator using Great Expectations."""
    
    def __init__(self, context_root: str = "./great_expectations"):
        """Initialize the data validator with Great Expectations context."""
        self.context_root = context_root
        self.context: Optional[DataContext] = None
        self._initialize_context()
    
    def _initialize_context(self):
        """Initialize Great Expectations context."""
        try:
            self.context = DataContext(context_root_dir=self.context_root)
            logger.info(f"Initialized Great Expectations context from {self.context_root}")
        except Exception as e:
            logger.warning(f"Could not initialize Great Expectations context: {e}")
            logger.info("Creating basic validator without GE context")
            self.context = None
    
    def validate_dataframe(
        self,
        df: pd.DataFrame,
        expectation_suite_name: Optional[str] = None,
        batch_kwargs: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Validate a DataFrame against an expectation suite.
        
        Args:
            df: DataFrame to validate
            expectation_suite_name: Name of the expectation suite
            batch_kwargs: Additional batch keyword arguments
            
        Returns:
            Dictionary with validation results
        """
        if not isinstance(df, pd.DataFrame):
            raise ValueError("Input must be a pandas DataFrame")
        
        try:
            # Create a Great Expectations dataset
            ge_df = PandasDataset(df)
            
            # If context is available, use expectation suite
            if self.context and expectation_suite_name:
                expectation_suite = self.context.get_expectation_suite(
                    expectation_suite_name
                )
                result = ge_df.validate(
                    expectation_suite=expectation_suite,
                    evaluation_parameters=None,
                    catch_exceptions=True
                )
                
                return {
                    "success": result.success,
                    "statistics": result.statistics,
                    "results": [
                        {
                            "expectation_type": r.expectation_config.expectation_type,
                            "success": r.success,
                            "result": r.result
                        }
                        for r in result.results
                    ]
                }
            else:
                # Basic validation without expectation suite
                return self._basic_validation(ge_df)
                
        except Exception as e:
            logger.error(f"Validation error: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def _basic_validation(self, ge_df: PandasDataset) -> Dict[str, Any]:
        """Perform basic validation checks."""
        results = []
        
        # Check for nulls
        for col in ge_df.columns:
            null_count = ge_df[col].isnull().sum()
            results.append({
                "expectation_type": "expect_column_values_to_not_be_null",
                "column": col,
                "success": null_count == 0,
                "result": {
                    "null_count": int(null_count),
                    "null_percent": float(null_count / len(ge_df) * 100)
                }
            })
        
        return {
            "success": all(r["success"] for r in results),
            "results": results,
            "statistics": {
                "evaluated_expectations": len(results),
                "successful_expectations": sum(1 for r in results if r["success"]),
                "unsuccessful_expectations": sum(1 for r in results if not r["success"])
            }
        }
    
    def create_expectation_suite(
        self,
        suite_name: str,
        expectations: Optional[list] = None
    ) -> ExpectationSuite:
        """Create a new expectation suite."""
        if not self.context:
            raise RuntimeError("Great Expectations context not initialized")
        
        suite = self.context.create_expectation_suite(
            expectation_suite_name=suite_name,
            overwrite_existing=True
        )
        
        if expectations:
            for expectation in expectations:
                suite.add_expectation(expectation)
        
        return suite

