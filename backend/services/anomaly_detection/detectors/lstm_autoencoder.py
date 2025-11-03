"""LSTM Autoencoder for complex temporal dependency detection."""
from typing import List, Optional, Tuple
import logging
import pandas as pd
import numpy as np
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers, callbacks
from sklearn.preprocessing import MinMaxScaler

from backend.services.anomaly_detection.detectors.base_detector import BaseDetector

logger = logging.getLogger(__name__)


class LSTMAutoencoder(BaseDetector):
    """
    LSTM Autoencoder for complex temporal dependencies.
    
    Ideal for:
    - Complex temporal patterns
    - Long-range dependencies
    - Non-linear relationships
    - Sequence-level anomalies
    """
    
    def __init__(
        self,
        sequence_length: int = 60,
        hidden_units: int = 64,
        encoding_dim: int = 32,
        epochs: int = 50,
        batch_size: int = 32,
        learning_rate: float = 0.001,
        validation_split: float = 0.2,
        enable_performance_mode: bool = True
    ):
        """
        Initialize LSTM Autoencoder.
        
        Args:
            sequence_length: Length of input sequences
            hidden_units: Number of LSTM units
            encoding_dim: Dimension of encoding layer
            epochs: Number of training epochs
            batch_size: Training batch size
            learning_rate: Learning rate for optimizer
            validation_split: Fraction of data for validation
            enable_performance_mode: Enable performance optimizations
        """
        self.model: Optional[keras.Model] = None
        self.scaler: Optional[MinMaxScaler] = None
        self.sequence_length = sequence_length
        self.hidden_units = hidden_units
        self.encoding_dim = encoding_dim
        self.epochs = epochs
        self.batch_size = batch_size
        self.learning_rate = learning_rate
        self.validation_split = validation_split
        self.enable_performance_mode = enable_performance_mode
        self.is_fitted = False
        self.reconstruction_threshold: Optional[float] = None
        
        # Performance optimizations
        if enable_performance_mode:
            # Use mixed precision for faster training
            tf.config.optimizer.set_jit(True)
            # Reduce memory footprint
            keras.backend.set_floatx('float32')
    
    def _create_sequences(self, data: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """
        Create sequences from time series data.
        
        Args:
            data: 1D array of values
            
        Returns:
            Tuple of (X, y) where X is sequences and y is targets
        """
        X, y = [], []
        
        for i in range(len(data) - self.sequence_length):
            X.append(data[i:i+self.sequence_length])
            y.append(data[i+self.sequence_length])
        
        return np.array(X), np.array(y)
    
    def _build_model(self, input_shape: Tuple[int, int]) -> keras.Model:
        """
        Build LSTM Autoencoder model.
        
        Args:
            input_shape: Shape of input sequences (sequence_length, features)
            
        Returns:
            Compiled Keras model
        """
        # Encoder
        encoder_input = layers.Input(shape=input_shape, name='encoder_input')
        
        # LSTM encoder layers
        encoder_lstm1 = layers.LSTM(
            self.hidden_units,
            return_sequences=True,
            name='encoder_lstm1'
        )(encoder_input)
        encoder_lstm2 = layers.LSTM(
            self.hidden_units // 2,
            return_sequences=False,
            name='encoder_lstm2'
        )(encoder_lstm1)
        
        # Encoding layer
        encoding = layers.Dense(
            self.encoding_dim,
            activation='relu',
            name='encoding'
        )(encoder_lstm2)
        
        # Decoder
        decoder_input = layers.RepeatVector(input_shape[0])(encoding)
        
        decoder_lstm1 = layers.LSTM(
            self.hidden_units // 2,
            return_sequences=True,
            name='decoder_lstm1'
        )(decoder_input)
        decoder_lstm2 = layers.LSTM(
            self.hidden_units,
            return_sequences=True,
            name='decoder_lstm2'
        )(decoder_lstm1)
        
        # Output layer
        decoder_output = layers.TimeDistributed(
            layers.Dense(input_shape[1]),
            name='decoder_output'
        )(decoder_lstm2)
        
        # Create model
        model = keras.Model(encoder_input, decoder_output, name='lstm_autoencoder')
        
        # Compile
        model.compile(
            optimizer=keras.optimizers.Adam(learning_rate=self.learning_rate),
            loss='mse',
            metrics=['mae']
        )
        
        return model
    
    def fit(self, data: pd.DataFrame, metric_name: str = "value"):
        """Train LSTM Autoencoder on historical data."""
        try:
            values = data[metric_name].values.reshape(-1, 1)
            
            # Remove NaN and infinite values
            values = values[~np.isnan(values).any(axis=1)]
            values = values[~np.isinf(values).any(axis=1)]
            
            if len(values) < self.sequence_length + 10:
                logger.warning(
                    f"Insufficient data for LSTM (need at least {self.sequence_length + 10} points)"
                )
                return
            
            # Scale data to [0, 1]
            self.scaler = MinMaxScaler()
            values_scaled = self.scaler.fit_transform(values)
            
            # Create sequences
            X, _ = self._create_sequences(values_scaled.flatten())
            
            # Reshape for LSTM (samples, timesteps, features)
            X = X.reshape((X.shape[0], X.shape[1], 1))
            
            if len(X) < 10:
                logger.warning("Insufficient sequences for training")
                return
            
            # Build model
            input_shape = (X.shape[1], X.shape[2])
            self.model = self._build_model(input_shape)
            
            if self.enable_performance_mode:
                logger.info("Training LSTM Autoencoder with performance optimizations")
            
            # Train model
            early_stopping = callbacks.EarlyStopping(
                monitor='val_loss',
                patience=10,
                restore_best_weights=True,
                verbose=0
            )
            
            reduce_lr = callbacks.ReduceLROnPlateau(
                monitor='val_loss',
                factor=0.5,
                patience=5,
                verbose=0
            )
            
            history = self.model.fit(
                X, X,  # Autoencoder: reconstruct input
                epochs=self.epochs,
                batch_size=self.batch_size,
                validation_split=self.validation_split,
                callbacks=[early_stopping, reduce_lr],
                verbose=0
            )
            
            # Calculate reconstruction threshold (95th percentile of training reconstruction errors)
            predictions = self.model.predict(X, verbose=0)
            reconstruction_errors = np.mean(np.square(X - predictions), axis=(1, 2))
            self.reconstruction_threshold = np.percentile(reconstruction_errors, 95)
            
            self.is_fitted = True
            
            final_loss = history.history['loss'][-1]
            logger.info(
                f"LSTM Autoencoder fitted on {len(X)} sequences. "
                f"Final loss: {final_loss:.6f}, Threshold: {self.reconstruction_threshold:.6f}"
            )
            
        except Exception as e:
            logger.error(f"Error fitting LSTM Autoencoder: {e}")
            self.is_fitted = False
    
    def predict(self, data: pd.DataFrame, metric_name: str = "value") -> List[bool]:
        """
        Predict anomalies using reconstruction error.
        
        Anomaly = reconstruction error exceeds threshold
        """
        if not self.is_fitted or self.model is None or self.scaler is None:
            # Auto-fit if not already fitted
            self.fit(data, metric_name)
            if not self.is_fitted:
                return [False] * len(data)
        
        try:
            values = data[metric_name].values.reshape(-1, 1)
            
            # Scale
            values_scaled = self.scaler.transform(values).flatten()
            
            # Create sequences
            if len(values_scaled) < self.sequence_length:
                # Not enough data for sequences - pad with first value
                padding = np.full(self.sequence_length - len(values_scaled), values_scaled[0])
                values_scaled = np.concatenate([padding, values_scaled])
            
            # Process in batches
            anomalies = []
            batch_size = min(1000, len(values_scaled) - self.sequence_length + 1)
            
            for i in range(len(values_scaled) - self.sequence_length + 1):
                sequence = values_scaled[i:i+self.sequence_length]
                sequence = sequence.reshape((1, self.sequence_length, 1))
                
                # Reconstruct
                reconstruction = self.model.predict(sequence, verbose=0)
                
                # Calculate reconstruction error
                error = np.mean(np.square(sequence - reconstruction))
                
                # Check if anomaly
                is_anomaly = error > self.reconstruction_threshold if self.reconstruction_threshold else False
                anomalies.append(is_anomaly)
            
            # Pad with False for initial points
            anomalies = [False] * (len(data) - len(anomalies)) + anomalies
            
            return anomalies
            
        except Exception as e:
            logger.error(f"Error in LSTM Autoencoder prediction: {e}")
            return [False] * len(data)
    
    def get_confidence_scores(self, data: pd.DataFrame, metric_name: str = "value") -> List[float]:
        """
        Get confidence scores based on reconstruction error.
        
        Higher reconstruction error = higher confidence in anomaly
        """
        if not self.is_fitted or self.model is None or self.scaler is None:
            return [0.0] * len(data)
        
        try:
            values = data[metric_name].values.reshape(-1, 1)
            values_scaled = self.scaler.transform(values).flatten()
            
            if len(values_scaled) < self.sequence_length:
                padding = np.full(self.sequence_length - len(values_scaled), values_scaled[0])
                values_scaled = np.concatenate([padding, values_scaled])
            
            confidences = []
            batch_size = min(1000, len(values_scaled) - self.sequence_length + 1)
            
            for i in range(len(values_scaled) - self.sequence_length + 1):
                sequence = values_scaled[i:i+self.sequence_length]
                sequence = sequence.reshape((1, self.sequence_length, 1))
                
                # Reconstruct
                reconstruction = self.model.predict(sequence, verbose=0)
                
                # Calculate reconstruction error
                error = np.mean(np.square(sequence - reconstruction))
                
                # Normalize to confidence (0-1)
                if self.reconstruction_threshold:
                    # Confidence increases with error above threshold
                    normalized_error = error / (self.reconstruction_threshold + 1e-6)
                    confidence = min(1.0, normalized_error)
                else:
                    confidence = 0.5  # Default if threshold not set
                
                confidences.append(confidence)
            
            # Pad with 0.0 for initial points
            confidences = [0.0] * (len(data) - len(confidences)) + confidences
            
            return confidences
            
        except Exception as e:
            logger.error(f"Error calculating LSTM Autoencoder confidence: {e}")
            return [0.0] * len(data)

