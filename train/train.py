"""
Training Script
Script to train LSTM model and save artifacts
This script should be run separately before starting the backend
"""

import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import numpy as np
import pickle
from sklearn.preprocessing import MinMaxScaler
from tensorflow import keras
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense, Dropout
from tensorflow.keras.callbacks import EarlyStopping, ModelCheckpoint, ReduceLROnPlateau
from tensorflow.keras.optimizers import Adam
from backend.config_loader import config

# Set random seeds
np.random.seed(42)
import tensorflow as tf
tf.random.set_seed(42)


def load_and_preprocess_data(file_path):
    """Load and preprocess data"""
    print(f"Loading data from {file_path}...")
    df = pd.read_csv(file_path)
    
    # Convert datetime
    df['upd_time'] = pd.to_datetime(df['upd_time'])
    df = df.sort_values('upd_time').reset_index(drop=True)
    
    # Handle missing values
    df = df.fillna(method='ffill').fillna(method='bfill')
    
    # Add time-based features
    df['hour'] = df['upd_time'].dt.hour
    df['day_of_week'] = df['upd_time'].dt.dayofweek
    df['day_of_month'] = df['upd_time'].dt.day
    df['month'] = df['upd_time'].dt.month
    df['hour_sin'] = np.sin(2 * np.pi * df['hour'] / 24)
    df['hour_cos'] = np.cos(2 * np.pi * df['hour'] / 24)
    df['is_business_hours'] = ((df['hour'] >= 8) & (df['hour'] <= 18)).astype(int)
    df['is_weekend'] = (df['day_of_week'] >= 5).astype(int)
    
    print(f"✓ Data loaded: {len(df)} records")
    return df


def create_sequences(data, sequence_length, target_index):
    """Create sequences for LSTM"""
    X, y = [], []
    for i in range(sequence_length, len(data)):
        X.append(data[i - sequence_length:i])
        y.append(data[i, target_index])
    return np.array(X), np.array(y)


def build_model(input_shape):
    """Build LSTM model"""
    model = Sequential([
        LSTM(units=128, return_sequences=True, input_shape=input_shape),
        Dropout(0.2),
        LSTM(units=64, return_sequences=True),
        Dropout(0.2),
        LSTM(units=32, return_sequences=False),
        Dropout(0.2),
        Dense(units=1)
    ])
    
    model.compile(
        optimizer=Adam(learning_rate=0.001),
        loss='mean_squared_error',
        metrics=['mae', 'mse']
    )
    
    return model


def main():
    """Main training function"""
    print("\n" + "="*70)
    print("HVAC LSTM Model Training")
    print("="*70 + "\n")
    
    # Load configuration
    data_config = config.get_data_config()
    model_config = config.get_model_config()
    
    # Load and preprocess data
    df = load_and_preprocess_data(data_config['train_data_path'])
    
    # Feature selection
    feature_columns = [
        'ChWVlvCmd', 'ChWVlvPos',
        'MaHumidity', 'MaTemp',
        'OFCCHum', 'OFCCTemp',
        'RaCO2', 'RaHumidity', 'RaTemp', 'RaTempSp',
        'SaFanVFDcmd', 'SaTemp',
        'hour_sin', 'hour_cos',
        'is_business_hours', 'is_weekend'
    ]
    
    data = df[feature_columns].values
    print(f"Features selected: {len(feature_columns)}")
    
    # Scale data
    scaler = MinMaxScaler(feature_range=(0, 1))
    scaled_data = scaler.fit_transform(data)
    print("✓ Data scaled")
    
    # Create sequences
    sequence_length = model_config['sequence_length']
    target_index = feature_columns.index('OFCCTemp')
    X, y = create_sequences(scaled_data, sequence_length, target_index)
    print(f"✓ Sequences created: {X.shape}")
    
    # Split data
    train_size = int(len(X) * 0.70)
    val_size = int(len(X) * 0.15)
    
    X_train = X[:train_size]
    y_train = y[:train_size]
    X_val = X[train_size:train_size + val_size]
    y_val = y[train_size:train_size + val_size]
    
    print(f"✓ Data split: Train={len(X_train)}, Val={len(X_val)}")
    
    # Build model
    input_shape = (X_train.shape[1], X_train.shape[2])
    model = build_model(input_shape)
    print("✓ Model built")
    print(f"  Total parameters: {model.count_params():,}")
    
    # Callbacks
    callbacks = [
        EarlyStopping(monitor='val_loss', patience=15, restore_best_weights=True, verbose=1),
        ModelCheckpoint('models/best_lstm_model.keras', monitor='val_loss', save_best_only=True, verbose=1),
        ReduceLROnPlateau(monitor='val_loss', factor=0.5, patience=5, min_lr=0.00001, verbose=1)
    ]
    
    # Train model
    print("\nStarting training...")
    history = model.fit(
        X_train, y_train,
        epochs=100,
        batch_size=32,
        validation_data=(X_val, y_val),
        callbacks=callbacks,
        verbose=1
    )
    
    print("\n✓ Training completed!")
    
    # Save model and artifacts
    os.makedirs('models', exist_ok=True)
    
    model.save('models/lstm_model.h5')
    print("✓ Model saved to models/lstm_model.h5")
    
    with open('models/scaler.pkl', 'wb') as f:
        pickle.dump(scaler, f)
    print("✓ Scaler saved to models/scaler.pkl")
    
    with open('models/feature_columns.pkl', 'wb') as f:
        pickle.dump(feature_columns, f)
    print("✓ Feature columns saved to models/feature_columns.pkl")
    
    print("\n" + "="*70)
    print("Training Complete! Model artifacts saved in 'models/' directory")
    print("="*70 + "\n")


if __name__ == "__main__":
    main()
