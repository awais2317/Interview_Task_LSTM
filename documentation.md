# HVAC LSTM Prediction System - Technical Documentation

## Overview

This HVAC temperature prediction system uses LSTM neural networks for time series forecasting to predict office temperature (OFCCTemp) based on historical HVAC sensor data from Air Handling Units. The system includes a FastAPI backend, PostgreSQL for storage, and follows a modular architecture for maintainability.

The project processes real HVAC data from two Air Handling Units (AHU-FH-02-01 for training, AHU-FH-02-03 for testing) and provides predictions through a REST API with authentication.

---

## Project Structure

```
test/
│
├── data/                          # Raw HVAC sensor data
│   ├── AHU-FH-02-01.csv          # Training dataset (13,387 records)
│   └── AHU-FH-02-03.csv          # Test/simulation dataset
│
├── config/                        # Configuration management
│   └── config.yaml               # Centralized YAML configuration
│
├── models/                        # Trained model artifacts
│   ├── hvac_lstm_model.keras     # Trained LSTM model (Keras format)
│   ├── hvac_lstm_model.h5        # Trained LSTM model (H5 format)
│   ├── scaler.pkl                # MinMaxScaler for data normalization
│   ├── feature_columns.pkl       # List of 16 feature names
│   ├── sequence_length.pkl       # Sequence length (60 timesteps)
│   └── target_index.pkl          # Target variable index
│
├── backend/                       # FastAPI backend application
│   ├── __init__.py
│   ├── app.py                    # Main FastAPI application
│   ├── auth.py                   # API key authentication
│   ├── db.py                     # PostgreSQL database operations
│   ├── model_adapter.py          # Model loading and inference
│   └── config_loader.py          # YAML configuration loader
│
├── train/                         # Model training
│   └── hvac-lstm-prediction.ipynb # Complete training pipeline notebook
│
├── requirements.txt               # Python dependencies
├── README.md                      # Project documentation
└── VERIFICATION_REPORT.md         # Verification and testing results
```

---

## System Architecture

The system follows a loosely-coupled, modular design:

1. **Training Layer** - Jupyter notebook for data preprocessing, model training, and evaluation
2. **Model Layer** - Saved LSTM model and preprocessing artifacts
3. **API Layer** - FastAPI backend with authentication and endpoints
4. **Storage Layer** - PostgreSQL for prediction history (optional)
5. **Configuration Layer** - YAML-based centralized configuration

---

## Training Module - `hvac-lstm-prediction.ipynb`

### Purpose
Core training notebook containing the complete machine learning pipeline from raw data to production-ready model.

### Technical Implementation

#### 1. Data Loading and Preprocessing

Two CSV files containing HVAC sensor readings:
- **AHU-FH-02-01.csv**: Training and validation (13,387 records)
- **AHU-FH-02-03.csv**: Testing and simulation

Preprocessing pipeline:
- Convert `upd_time` to datetime with mixed format parsing
- Sort chronologically (critical for time series)
- Handle missing values using forward fill + backward fill

#### 2. Feature Engineering

16 features combining raw sensor readings with temporal patterns:

**Raw HVAC Features (12):**
- `ChWVlvCmd`, `ChWVlvPos` - Chilled water valve control
- `MaHumidity`, `MaTemp` - Mixed air conditions
- `OFCCHum`, `OFCCTemp` - Office conditions (target variable)
- `RaCO2`, `RaHumidity`, `RaTemp`, `RaTempSp` - Return air parameters
- `SaFanVFDcmd`, `SaTemp` - Supply air parameters

**Engineered Temporal Features (4):**
- `hour_sin`, `hour_cos` - Cyclical encoding of hour (prevents discontinuity at midnight)
- `is_business_hours` - Binary flag for 8 AM to 6 PM
- `is_weekend` - Binary flag for Saturday/Sunday

Cyclical encoding treats time as circular (hour 23 is close to hour 0).

#### 3. Data Normalization

MinMaxScaler normalizes all features to [0, 1] range. Scaler is fitted only on training data to prevent data leakage. Same scaler transforms validation and test sets.

#### 4. Sequence Generation

Creates sequences of 60 consecutive timesteps for LSTM input. Each sequence predicts the next value.

**Data Split:**
- Training: 70%
- Validation: 15%
- Testing: 15%

#### 5. LSTM Architecture

Stacked LSTM with three layers:

```
Input: (batch_size, 60, 16)
    ↓
LSTM Layer 1: 128 units, return_sequences=True
Dropout: 0.2
    ↓
LSTM Layer 2: 64 units, return_sequences=True
Dropout: 0.2
    ↓
LSTM Layer 3: 32 units, return_sequences=False
Dropout: 0.2
    ↓
Dense Layer: 1 unit
    ↓
Output: Predicted temperature
```

**Total Parameters:** 136,097

#### 6. Training Configuration

```
Optimizer: Adam (learning_rate=0.001)
Loss Function: MSE (Mean Squared Error)
Metrics: MAE, MSE
Batch Size: 32
Max Epochs: 100
```

**Callbacks:**
- **EarlyStopping**: Stops if validation loss doesn't improve for 15 epochs
- **ModelCheckpoint**: Saves best model based on validation loss
- **ReduceLROnPlateau**: Reduces learning rate by 50% if plateau detected

#### 7. Training Results

```
Test Set Metrics:
- RMSE: 0.3060°C
- MAE:  0.1544°C
- MAPE: 0.9766%
- R²:   0.9899

Training Convergence:
- Training Loss: 0.000488
- Validation Loss: 0.000441
- No overfitting detected
```

Model predicts temperature with average error of 0.15°C.

#### 8. Model Artifacts

Saved in `models/` directory:
- `hvac_lstm_model.keras` - Main model (Keras 3.x format)
- `hvac_lstm_model.h5` - Backup model (H5 format)
- `scaler.pkl` - Fitted MinMaxScaler
- `feature_columns.pkl` - List of 16 feature names
- `sequence_length.pkl` - Value: 60
- `target_index.pkl` - Index of OFCCTemp in feature list

---

## Backend Modules - FastAPI Application

Backend provides REST API for predictions with five modular files.

---

### 1. `config_loader.py` - Configuration Management

**Purpose:** Centralized YAML configuration management.

**Key Features:**
- YAML parsing with `yaml.safe_load()`
- Nested key access using dot notation (e.g., `config.get('api.api_key')`)
- Default value support
- Specific getter methods for each config section
- Global singleton instance

**Usage:**
```python
from backend.config_loader import config

model_path = config.get('model.model_path')
db_config = config.get_database_config()
```

---

### 2. `auth.py` - API Key Authentication

**Purpose:** API key-based authentication for endpoint security.

**Implementation:**
- Uses FastAPI Security with APIKeyHeader
- Validates `X-API-Key` header against configured key
- Returns HTTP 401 for missing key, 403 for invalid key
- Integrates with FastAPI dependency injection

**Security Flow:**
1. Client sends request with `X-API-Key` header
2. `verify_api_key()` validates before endpoint execution
3. Endpoint runs only if authentication succeeds

---

### 3. `model_adapter.py` - Model Loading and Inference

**Purpose:** Bridge between trained LSTM model and API.

**Key Methods:**

**`load_model()`**
- Loads Keras model from `.keras` file
- Loads preprocessing artifacts (scaler, feature columns)
- Gets sequence length from config

**`load_test_data()`**
- Loads CSV for prediction source
- Converts timestamps with mixed format support
- Sorts chronologically
- Applies feature engineering (hour_sin, hour_cos, business hours, weekend flags)

**`get_sequence_from_row(row_id)`**
- Extracts 60 consecutive timesteps ending at `row_id`
- Selects 16 features used in training
- Applies MinMaxScaler transformation
- Validates row_id bounds (>= 60, < total rows)

**`predict(sequence)`**
- Reshapes input to (1, 60, 16) for LSTM
- Makes prediction using loaded model
- Performs inverse scaling to get actual temperature
- Returns prediction with metadata

**`predict_from_row(row_id)`**
- High-level method combining all steps
- Returns complete prediction result with actual value comparison

---

### 4. `db.py` - Database Operations

**Purpose:** PostgreSQL operations for prediction history storage (optional).

**Database Schema:**
```sql
CREATE TABLE predictions (
    id SERIAL PRIMARY KEY,
    timestamp TIMESTAMP NOT NULL,
    row_id INTEGER,
    input_features JSONB NOT NULL,
    prediction_result JSONB NOT NULL,
    api_key VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

**JSONB Benefits:**
- Flexible schema for varying prediction structures
- Efficient indexing and querying
- Stores complex nested data without schema modifications

**Key Methods:**
- `connect()` / `disconnect()` - Connection management with RealDictCursor
- `create_table()` - Creates table if not exists (idempotent)
- `insert_prediction()` - Stores prediction with JSON conversion, returns record ID
- `get_all_predictions(limit)` - Retrieves history with pagination
- `get_prediction_by_id()` - Fetches specific prediction

---

### 5. `app.py` - FastAPI Main Application

**Purpose:** Main application defining all API endpoints.

**Pydantic Models:**
```python
class PredictionRequest(BaseModel):
    row_id: int = Field(..., ge=60)

class PredictionResponse(BaseModel):
    success: bool
    message: str
    data: Optional[Dict[str, Any]]
    timestamp: str
```

**Lifecycle Events:**
- **Startup**: Load model, load test data, optionally connect database
- **Shutdown**: Clean up resources

**API Endpoints:**

**`GET /` - Root**
- Public endpoint
- Returns API information and available endpoints

**`GET /health` - Health Check**
- Public endpoint
- Checks model loaded and database connection status

**`GET /info` - System Info**
- Protected (requires API key)
- Returns model configuration and feature information

**`POST /predict` - Prediction**
- Protected (requires API key)
- Makes prediction using model adapter
- Optionally stores in database
- Returns comprehensive result with metadata

**Error Handling:**
- Pydantic validation errors → 422
- Authentication errors → 401/403
- Value errors → 400
- Server errors → 500

---

## Configuration File - `config.yaml`

Centralized YAML configuration for all system components.

```yaml
model:
  model_path: "models/hvac_lstm_model.keras"
  scaler_path: "models/scaler.pkl"
  feature_columns_path: "models/feature_columns.pkl"
  sequence_length: 60

data:
  train_data_path: "data/AHU-FH-02-01.csv"
  test_data_path: "data/AHU-FH-02-03.csv"

prediction:
  step_size: 1
  horizon: 1

database:
  host: "localhost"
  port: 5432
  database: "hvac_predictions"
  user: "postgres"
  password: "postgres"

api:
  host: "0.0.0.0"
  port: 8000
  api_key: "hvac_secure_api_key_2025"
```

---

## Model Performance Summary

**Training Results (13,387 records from AHU-FH-02-01):**

```
Test Set Performance:
- RMSE: 0.3060°C
- MAE:  0.1544°C
- MAPE: 0.9766%
- R²:   0.9899

Training Convergence:
- Training Loss:   0.000488
- Validation Loss: 0.000441
- Early stopping at epoch 57
```

**Model Architecture:**
```
Input: 60 timesteps × 16 features
LSTM(128) + Dropout(0.2)
LSTM(64) + Dropout(0.2)
LSTM(32) + Dropout(0.2)
Dense(1)
Output: Predicted temperature

Total Parameters: 136,097
```

---

## Usage

### Training Model
```bash
jupyter notebook train/hvac-lstm-prediction.ipynb
# Execute all cells to train and save model artifacts
```

### Starting Backend
```bash
pip install -r requirements.txt
python backend/app.py
# Or: uvicorn backend.app:app --host 0.0.0.0 --port 8000
```

### Making Predictions

**cURL:**
```bash
curl -X POST http://localhost:8000/predict \
  -H "X-API-Key: hvac_secure_api_key_2025" \
  -H "Content-Type: application/json" \
  -d '{"row_id": 100}'
```

**Python:**
```python
import requests

response = requests.post(
    "http://localhost:8000/predict",
    headers={"X-API-Key": "hvac_secure_api_key_2025"},
    json={"row_id": 100}
)
print(response.json())
```

**Response:**
```json
{
  "success": true,
  "message": "Prediction successful",
  "data": {
    "row_id": 100,
    "prediction": {
      "predicted_temperature": 22.45,
      "unit": "°C",
      "actual_temperature": 22.50,
      "error": 0.05
    }
  },
  "timestamp": "2025-11-17T10:30:00"
}
```

---

## Troubleshooting

**Model Loading Error**
- Ensure model files exist in `models/` directory
- Run training notebook to generate artifacts

**Database Connection Error**
- Check PostgreSQL is running
- Verify credentials in `config.yaml`
- Or comment out database operations in `app.py`

**API Key Error**
- Verify header matches config: `X-API-Key: hvac_secure_api_key_2025`

**Row ID Error**
- Row ID must be >= 60 and < total rows in test dataset

---

## Technical Rationale

**LSTM Architecture:**
- Captures temporal dependencies in sequential data
- Maintains long-term memory of HVAC patterns
- Well-suited for time series forecasting

**60 Timesteps:**
- Represents ~1 hour of data
- Captures short-term HVAC dynamics
- Balance between context and computational cost

**Cyclical Time Encoding:**
- Preserves circular nature of time (hour 23 near hour 0)
- Prevents discontinuities in temporal patterns
- Improves model understanding of daily cycles

**MinMaxScaler:**
- Normalizes features to [0, 1] range
- Improves neural network convergence
- Easy to inverse transform predictions

**JSONB Schema:**
- Flexible schema for evolving prediction structures
- Efficient indexing and querying
- No schema modifications when adding features
