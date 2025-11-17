# HVAC LSTM Prediction System

## Project Overview
This project implements an LSTM-based prediction system for HVAC (Air Handling Unit) temperature forecasting with a complete backend API integration. The system follows a modular, loosely-coupled architecture with proper authentication, database storage, and configuration management.

## Project Structure
```
project/
│
├── data/                          # Data directory
│   ├── AHU-FH-02-01.csv          # Training data
│   └── AHU-FH-02-03.csv          # Test data
│
├── config/                        # Configuration directory
│   └── config.yaml               # YAML configuration file
│
├── models/                        # Model artifacts directory
│   ├── lstm_model.h5             # Trained LSTM model
│   ├── scaler.pkl                # MinMaxScaler for preprocessing
│   └── feature_columns.pkl       # Feature column names
│
├── backend/                       # Backend application
│   ├── app.py                    # FastAPI main application
│   ├── auth.py                   # Authentication module
│   ├── db.py                     # Database operations
│   ├── model_adapter.py          # Model loading and prediction
│   └── config_loader.py          # Configuration loader
│
├── train/                         # Training scripts
│   └── train.py                  # Model training script
│
├── HVAC_LSTM_Prediction.ipynb    # Jupyter notebook for exploration
├── requirements.txt               # Python dependencies
└── README.md                      # This file
```

## Features
- ✅ LSTM model for time series temperature prediction
- ✅ FastAPI backend with RESTful endpoints
- ✅ Token-based API authentication
- ✅ PostgreSQL database for prediction storage
- ✅ YAML-based configuration management
- ✅ Modular and loosely coupled design
- ✅ Comprehensive error handling

## Setup Instructions

### 1. Prerequisites
- Python 3.8 or higher
- PostgreSQL 12 or higher
- pip (Python package manager)

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Database Setup
Create PostgreSQL database:
```sql
CREATE DATABASE hvac_predictions;
```

Update database credentials in `config/config.yaml`:
```yaml
database:
  host: "localhost"
  port: 5432
  database: "hvac_predictions"
  user: "your_username"
  password: "your_password"
```

### 4. Data Preparation
Place your CSV files in the `data/` directory:
- `data/AHU-FH-02-01.csv` - Training data
- `data/AHU-FH-02-03.csv` - Test data

### 5. Train the Model
Run the training script to create model artifacts:
```bash
python train/train.py
```

This will create:
- `models/lstm_model.h5`
- `models/scaler.pkl`
- `models/feature_columns.pkl`

### 6. Start the Backend Server
```bash
python backend/app.py
```

Or using uvicorn directly:
```bash
uvicorn backend.app:app --host 0.0.0.0 --port 8000
```

### Quick Start (Windows PowerShell)
If you're on Windows, you can use the helper script to create a virtual environment, install dependencies, optionally start a local Postgres container using Docker and run the backend:

```powershell
# Without DB
.\scripts\start-backend.ps1

# With a local Postgres container using Docker
.\scripts\start-backend.ps1 -WithDB
```

The API will be available at: `http://localhost:8000`

## API Usage

### Authentication
All endpoints (except `/` and `/health`) require API key authentication.

Add the following header to your requests:
```
X-API-Key: hvac_secure_api_key_2025
```

You can change the API key in `config/config.yaml`.

### Endpoints

#### 1. Root Endpoint
```bash
GET /
```
Returns API information and available endpoints.

#### 2. Health Check
```bash
GET /health
```
Check system health status.

#### 3. System Information
```bash
GET /info
Header: X-API-Key: hvac_secure_api_key_2025
```
Get information about model and test data.

#### 4. Make Prediction
```bash
POST /predict
Header: X-API-Key: hvac_secure_api_key_2025
Content-Type: application/json

Body:
{
  "row_id": 100
}
```

Response:
```json
{
  "success": true,
  "message": "Prediction successful",
  "data": {
    "row_id": 100,
    "timestamp": "2025-01-29 16:00:00",
    "input_features": {...},
    "prediction": {
      "predicted_temperature": 22.45,
      "unit": "°C",
      "target_variable": "OFCCTemp",
      "actual_temperature": 22.50,
      "error": 0.05
    }
  },
  "record_id": 1,
  "timestamp": "2025-11-15T10:30:00"
}
```

#### 5. Get Prediction History
```bash
GET /history?limit=100
Header: X-API-Key: hvac_secure_api_key_2025
```
Retrieve stored predictions from database.

### Example Using cURL

```bash
# Health check
curl http://localhost:8000/health

# Get info
curl -H "X-API-Key: hvac_secure_api_key_2025" http://localhost:8000/info

# Make prediction
curl -X POST http://localhost:8000/predict \
  -H "X-API-Key: hvac_secure_api_key_2025" \
  -H "Content-Type: application/json" \
  -d '{"row_id": 100}'

# Get history
curl -H "X-API-Key: hvac_secure_api_key_2025" http://localhost:8000/history?limit=10
```

### Example Using Python

```python
import requests

API_URL = "http://localhost:8000"
API_KEY = "hvac_secure_api_key_2025"
HEADERS = {"X-API-Key": API_KEY}

# Make prediction
response = requests.post(
    f"{API_URL}/predict",
    headers=HEADERS,
    json={"row_id": 100}
)

print(response.json())
```

## Configuration

Edit `config/config.yaml` to customize:

- Model paths and parameters
- Data file locations
- Database credentials
- API settings (host, port, API key)
- Prediction parameters (step size, horizon)

## Module Documentation

### 1. config_loader.py
Handles loading and accessing YAML configuration.
- `ConfigLoader`: Main class for configuration management
- Supports nested key access with dot notation
- Provides specific getters for each config section

### 2. auth.py
Implements API key authentication.
- `verify_api_key()`: Dependency function for FastAPI
- Validates API key from `X-API-Key` header
- Returns 401/403 errors for invalid/missing keys

### 3. db.py
Manages PostgreSQL database operations.
- `Database`: Main database handler class
- `connect()`: Establish database connection
- `create_table()`: Create predictions table
- `insert_prediction()`: Store prediction records
- `get_all_predictions()`: Retrieve history

### 4. model_adapter.py
Handles model loading and predictions.
- `ModelAdapter`: Main adapter class
- `load_model()`: Load LSTM model and artifacts
- `load_test_data()`: Load and preprocess test data
- `predict_from_row()`: Make prediction for specific row
- Handles feature engineering and scaling

### 5. app.py
FastAPI application with endpoints.
- Implements all API endpoints
- Uses dependency injection for auth
- Handles request validation with Pydantic
- Stores predictions in database
- Comprehensive error handling

### 6. train.py
Training script for LSTM model.
- Load and preprocess training data
- Create sequences for LSTM
- Build and train model
- Save model artifacts

## Technical Details

### LSTM Model Architecture
- Input: 60 time steps × 16 features
- LSTM Layer 1: 128 units + Dropout(0.2)
- LSTM Layer 2: 64 units + Dropout(0.2)
- LSTM Layer 3: 32 units + Dropout(0.2)
- Output: Dense(1) - Temperature prediction

### Features Used
1. ChWVlvCmd, ChWVlvPos - Valve control
2. MaHumidity, MaTemp - Mixed air parameters
3. OFCCHum, OFCCTemp - Office conditions (target)
4. RaCO2, RaHumidity, RaTemp, RaTempSp - Return air
5. SaFanVFDcmd, SaTemp - Supply air
6. hour_sin, hour_cos - Cyclical time encoding
7. is_business_hours, is_weekend - Binary indicators

### Database Schema
```sql
Table: predictions
- id: SERIAL PRIMARY KEY
- timestamp: TIMESTAMP NOT NULL
- row_id: INTEGER
- input_features: JSONB NOT NULL
- prediction_result: JSONB NOT NULL
- api_key: VARCHAR(255) NOT NULL
- created_at: TIMESTAMP DEFAULT CURRENT_TIMESTAMP
```

## Troubleshooting

### Model Loading Error
Ensure model files exist in `models/` directory. Run `train/train.py` first.

### Database Connection Error
- Check PostgreSQL is running
- Verify credentials in `config/config.yaml`
- Ensure database exists

### API Key Error
Check the API key matches in:
- Your request header
- `config/config.yaml` file

### Row ID Error
Row ID must be:
- Greater than or equal to sequence_length (60)
- Less than total rows in test data

## Performance Metrics

Expected model performance:
- RMSE: < 1.0°C
- MAE: < 0.8°C
- MAPE: < 5%
- R²: > 0.90

## Future Enhancements

1. Multi-step ahead prediction
2. Real-time data streaming
3. Model retraining pipeline
4. Dashboard for visualization
5. Docker containerization
6. CI/CD integration

## Contact & Support

For issues or questions, please refer to the project documentation.

## License

This project is created for educational and evaluation purposes.
