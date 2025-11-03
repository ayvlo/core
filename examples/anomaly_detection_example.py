"""Example usage of anomaly detection engine."""
import logging
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

from anomaly_detection.engine import AnomalyDetectionEngine
from anomaly_detection.performance import PerformanceOptimizedEngine
from anomaly_detection.integration import RealTimeAnomalyDetector

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def generate_sample_data(n_points: int = 1000, with_anomalies: bool = True) -> pd.DataFrame:
    """Generate sample time series data with anomalies."""
    # Generate timestamps
    start_time = datetime.now() - timedelta(days=30)
    timestamps = [start_time + timedelta(hours=i) for i in range(n_points)]
    
    # Generate normal time series (sine wave with trend)
    t = np.arange(n_points)
    trend = 100 + 0.1 * t
    seasonal = 10 * np.sin(2 * np.pi * t / 24)  # Daily seasonality
    weekly = 5 * np.sin(2 * np.pi * t / (24 * 7))  # Weekly seasonality
    noise = np.random.normal(0, 2, n_points)
    
    values = trend + seasonal + weekly + noise
    
    # Inject anomalies if requested
    if with_anomalies:
        # Add spike anomalies
        anomaly_indices = np.random.choice(n_points, size=int(n_points * 0.05), replace=False)
        for idx in anomaly_indices:
            values[idx] += np.random.choice([-50, 50])  # Large spike
        
        # Add trend break
        break_idx = n_points // 2
        values[break_idx:] += 20  # Sudden trend change
    
    # Create DataFrame
    df = pd.DataFrame({
        'timestamp': timestamps,
        'value': values
    })
    
    return df


def example_basic_detection():
    """Example: Basic anomaly detection."""
    logger.info("=" * 60)
    logger.info("Example 1: Basic Anomaly Detection")
    logger.info("=" * 60)
    
    # Generate sample data
    df = generate_sample_data(n_points=500)
    
    # Initialize engine
    engine = AnomalyDetectionEngine()
    
    # Fit models on first half of data
    train_data = df.iloc[:len(df)//2]
    for model_name, model in engine.models.items():
        try:
            model.fit(train_data, metric_name="value")
            logger.info(f"Fitted {model_name} model")
        except Exception as e:
            logger.warning(f"Could not fit {model_name}: {e}")
    
    # Detect anomalies on second half
    test_data = df.iloc[len(df)//2:]
    results = engine.detect(test_data, metric_name="value")
    
    # Analyze results
    anomalies = [r for r in results if r.is_anomaly]
    logger.info(f"\nDetected {len(anomalies)} anomalies out of {len(results)} points")
    
    # Show top anomalies
    if anomalies:
        anomalies_sorted = sorted(anomalies, key=lambda x: x.confidence, reverse=True)
        logger.info("\nTop 5 anomalies:")
        for i, anomaly in enumerate(anomalies_sorted[:5], 1):
            logger.info(
                f"{i}. Confidence: {anomaly.confidence:.1f}%, "
                f"Severity: {anomaly.severity}, "
                f"Value: {anomaly.metric_value:.2f}"
            )
    
    # Show model metrics
    metrics = engine.get_model_metrics()
    logger.info("\nModel Metrics:")
    for model_name, metric in metrics.items():
        logger.info(
            f"  {model_name}: "
            f"Accuracy: {metric['accuracy']:.3f}, "
            f"Weight: {metric['weight']:.3f}"
        )


def example_performance_optimized():
    """Example: Performance-optimized detection for large datasets."""
    logger.info("=" * 60)
    logger.info("Example 2: Performance-Optimized Detection (1M+ points)")
    logger.info("=" * 60)
    
    # Generate large dataset
    logger.info("Generating 1M data points...")
    df = generate_sample_data(n_points=1000000, with_anomalies=True)
    
    # Initialize performance-optimized engine
    engine = PerformanceOptimizedEngine(
        batch_size=50000,
        enable_parallel=True
    )
    
    # Fit models (on smaller sample for speed)
    sample_data = df.iloc[:10000]
    for model_name, model in engine.models.items():
        try:
            model.fit(sample_data, metric_name="value")
        except Exception as e:
            logger.warning(f"Could not fit {model_name}: {e}")
    
    # Detect anomalies (performance test)
    logger.info("Detecting anomalies...")
    import time
    start = time.time()
    
    results = engine.detect(df, metric_name="value")
    
    elapsed = time.time() - start
    
    # Results
    anomalies = [r for r in results if r.is_anomaly]
    logger.info(f"\nProcessed {len(df):,} points in {elapsed:.3f} seconds")
    logger.info(f"Rate: {len(df)/elapsed:,.0f} points/second")
    logger.info(f"Detected {len(anomalies)} anomalies")
    
    # Check performance target
    if elapsed < 5.0:
        logger.info("✓ Performance target met: 1M points in <5 seconds")
    else:
        logger.warning(f"✗ Performance target not met: {elapsed:.3f}s > 5.0s")


def example_real_time_detection():
    """Example: Real-time anomaly detection."""
    logger.info("=" * 60)
    logger.info("Example 3: Real-Time Anomaly Detection")
    logger.info("=" * 60)
    
    # Initialize real-time detector
    detector = RealTimeAnomalyDetector()
    
    # Simulate real-time events
    logger.info("Simulating real-time metric events...")
    
    for i in range(100):
        event = {
            "metric_name": "mrr",
            "value": 10000 + np.random.normal(0, 500),
            "timestamp": (datetime.now() - timedelta(hours=100-i)).isoformat(),
            "source": "stripe"
        }
        
        # Inject anomaly occasionally
        if i == 50:
            event["value"] = 5000  # Sudden drop
        
        result = detector.process_metric_event(event)
        
        if result and result.is_anomaly:
            logger.warning(
                f"ANOMALY DETECTED at event {i}: "
                f"{result.severity.upper()} - "
                f"Confidence: {result.confidence:.1f}%, "
                f"Value: {result.metric_value:.2f}"
            )


def example_seasonal_patterns():
    """Example: Detecting anomalies in seasonal patterns (MRR cycles)."""
    logger.info("=" * 60)
    logger.info("Example 4: Seasonal Pattern Detection (MRR Cycles)")
    logger.info("=" * 60)
    
    # Generate monthly recurring revenue data with seasonality
    dates = pd.date_range(start='2023-01-01', periods=365, freq='D')
    
    # Base MRR with growth
    base_mrr = 50000
    growth = np.linspace(0, 10000, 365)
    
    # Seasonality: higher at month end (billing cycles)
    monthly_cycle = 2000 * np.sin(2 * np.pi * dates.dayofmonth / 30)
    
    # Weekly pattern: lower on weekends
    weekly_pattern = -500 * (dates.dayofweek >= 5).astype(int)
    
    # Noise
    noise = np.random.normal(0, 500, 365)
    
    mrr_values = base_mrr + growth + monthly_cycle + weekly_pattern + noise
    
    # Add anomaly: sudden drop
    mrr_values[200] -= 10000
    
    df = pd.DataFrame({
        'timestamp': dates,
        'value': mrr_values
    })
    
    # Detect with Prophet (best for seasonality)
    engine = AnomalyDetectionEngine()
    
    # Fit Prophet specifically
    engine.models['prophet'].fit(df, metric_name="value")
    
    # Detect anomalies
    results = engine.detect(df, metric_name="value")
    
    # Find anomalies
    anomalies = [r for r in results if r.is_anomaly]
    logger.info(f"Detected {len(anomalies)} anomalies in MRR data")
    
    # Show when anomalies occurred
    for anomaly in anomalies[:5]:
        logger.info(
            f"  Anomaly at {anomaly.timestamp}: "
            f"MRR dropped to {anomaly.metric_value:.0f} "
            f"(Confidence: {anomaly.confidence:.1f}%, Severity: {anomaly.severity})"
        )


if __name__ == "__main__":
    # Run examples
    example_basic_detection()
    print("\n")
    
    example_performance_optimized()
    print("\n")
    
    example_real_time_detection()
    print("\n")
    
    example_seasonal_patterns()

