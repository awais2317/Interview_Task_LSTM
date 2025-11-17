"""
Model Adapter Module
Handles model loading and prediction operations
"""

import numpy as np
import pandas as pd
import pickle
from tensorflow import keras
from typing import Dict, Any, List
from backend.config_loader import config


class ModelAdapter:
    """Adapter for loading and using the trained LSTM model"""
    
    def __init__(self):
        """Initialize the model adapter"""
        self.model = None
        self.scaler = None
        self.feature_columns = None
        self.sequence_length = None
        self.model_config = config.get_model_config()
        self.test_data = None
    
    def load_model(self):
        """Load the trained LSTM model and preprocessing artifacts"""
        try:
            # Load model
            model_path = self.model_config.get('model_path')
            self.model = keras.models.load_model(model_path)
            print(f"✓ Model loaded from {model_path}")
            
            # Load scaler
            scaler_path = self.model_config.get('scaler_path')
            with open(scaler_path, 'rb') as f:
                self.scaler = pickle.load(f)
            print(f"✓ Scaler loaded from {scaler_path}")
            
            # Load feature columns
            feature_columns_path = self.model_config.get('feature_columns_path')
            with open(feature_columns_path, 'rb') as f:
                self.feature_columns = pickle.load(f)
            print(f"✓ Feature columns loaded from {feature_columns_path}")
            
            # Get sequence length
            self.sequence_length = self.model_config.get('sequence_length', 60)
            print(f"✓ Sequence length: {self.sequence_length}")
            
        except Exception as e:
            print(f"✗ Error loading model: {e}")
            raise
    
    def load_test_data(self):
        """Load test data from CSV"""
        try:
            data_config = config.get_data_config()
            test_data_path = data_config.get('test_data_path')
            
            self.test_data = pd.read_csv(test_data_path)
            # Use mixed format to handle inconsistent datetime formats
            self.test_data['upd_time'] = pd.to_datetime(self.test_data['upd_time'], format='mixed', errors='coerce')
            self.test_data = self.test_data.sort_values('upd_time').reset_index(drop=True)
            
            # Add time-based features
            self.test_data['hour'] = self.test_data['upd_time'].dt.hour
            self.test_data['day_of_week'] = self.test_data['upd_time'].dt.dayofweek
            self.test_data['day_of_month'] = self.test_data['upd_time'].dt.day
            self.test_data['month'] = self.test_data['upd_time'].dt.month
            self.test_data['hour_sin'] = np.sin(2 * np.pi * self.test_data['hour'] / 24)
            self.test_data['hour_cos'] = np.cos(2 * np.pi * self.test_data['hour'] / 24)
            self.test_data['is_business_hours'] = ((self.test_data['hour'] >= 8) & 
                                                     (self.test_data['hour'] <= 18)).astype(int)
            self.test_data['is_weekend'] = (self.test_data['day_of_week'] >= 5).astype(int)
            
            print(f"✓ Test data loaded: {len(self.test_data)} records")
            
        except Exception as e:
            print(f"✗ Error loading test data: {e}")
            raise
    
    def get_sequence_from_row(self, row_id: int) -> np.ndarray:
        """
        Get sequence of data for prediction from row ID
        
        Args:
            row_id: Row ID in test data
            
        Returns:
            Sequence array for prediction
        """
        if row_id < self.sequence_length:
            raise ValueError(f"Row ID must be >= {self.sequence_length}")
        
        if row_id >= len(self.test_data):
            raise ValueError(f"Row ID must be < {len(self.test_data)}")
        
        # Extract sequence
        start_idx = row_id - self.sequence_length
        end_idx = row_id
        
        sequence_data = self.test_data.iloc[start_idx:end_idx][self.feature_columns].values
        
        # Scale the sequence
        scaled_sequence = self.scaler.transform(sequence_data)
        
        return scaled_sequence
    
    def predict(self, sequence: np.ndarray) -> Dict[str, Any]:
        """
        Make prediction using the LSTM model
        
        Args:
            sequence: Input sequence (shape: sequence_length x features)
            
        Returns:
            Dictionary containing prediction results
        """
        # Reshape for model input (1, sequence_length, features)
        input_data = sequence.reshape(1, sequence.shape[0], sequence.shape[1])
        
        # Make prediction
        prediction_scaled = self.model.predict(input_data, verbose=0)
        
        # Inverse transform to get actual temperature
        target_index = self.feature_columns.index('OFCCTemp')
        n_features = len(self.feature_columns)
        
        prediction_full = np.zeros((1, n_features))
        prediction_full[0, target_index] = prediction_scaled[0, 0]
        prediction_original = self.scaler.inverse_transform(prediction_full)[0, target_index]
        
        return {
            'predicted_temperature': float(prediction_original),
            'unit': '°C',
            'target_variable': 'OFCCTemp'
        }
    
    def predict_from_row(self, row_id: int) -> Dict[str, Any]:
        """
        Make prediction from row ID
        
        Args:
            row_id: Row ID in test data
            
        Returns:
            Dictionary containing prediction results and metadata
        """
        # Get sequence
        sequence = self.get_sequence_from_row(row_id)
        
        # Get input features (last row of sequence)
        input_features = self.test_data.iloc[row_id - 1][self.feature_columns].to_dict()
        
        # Make prediction
        prediction_result = self.predict(sequence)
        
        # Get actual value if available
        if row_id < len(self.test_data):
            actual_value = float(self.test_data.iloc[row_id]['OFCCTemp'])
            prediction_result['actual_temperature'] = actual_value
            prediction_result['error'] = abs(prediction_result['predicted_temperature'] - actual_value)
        
        return {
            'row_id': row_id,
            'timestamp': str(self.test_data.iloc[row_id]['upd_time']),
            'input_features': input_features,
            'prediction': prediction_result
        }
    
    def get_test_data_info(self) -> Dict[str, Any]:
        """Get information about test data"""
        return {
            'total_records': len(self.test_data),
            'valid_row_range': f"{self.sequence_length} to {len(self.test_data) - 1}",
            'date_range': f"{self.test_data['upd_time'].min()} to {self.test_data['upd_time'].max()}"
        }


# Global model adapter instance
model_adapter = ModelAdapter()
