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
├── HVAC_LSTM_Prediction.ipynb    # Jupyter notebook for exploration
│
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
**Using pgAdmin:**
1. Open pgAdmin 4
2. Create database: Right-click **Databases** → **Create** → **Database**
   - Name: `hvac_predictions`
3. Create user: Right-click **Login/Group Roles** → **Create** → **Login/Group Role**
   - General tab: Name = `hvac_user`
   - Definition tab: Password = `StrongPassword123!`
   - Privileges tab: Check **Can login?**
4. Grant permissions: Right-click **hvac_predictions** → **Query Tool**, run:
   ```sql
   GRANT ALL ON SCHEMA public TO hvac_user;
   ```

**Database credentials are already configured in `config/config.yaml`:**
```yaml
database:
  host: "localhost"
  port: 5432
  database: "hvac_predictions"
  user: "hvac_user"
  password: "StrongPassword123!"
```

### 4. Data Preparation
Place your CSV files in the `data/` directory:
- `data/AHU-FH-02-01.csv` - Training data
- `data/AHU-FH-02-03.csv` - Test data

### 5. Train the Model
Run the training notebook "hvac-lstm-prediction.ipynb" to create model artifacts:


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
 $env:PYTHONPATH = (Get-Location).Path  
 python -m uvicorn backend.app:app --host 127.0.0.1 --port 8000 --reload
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
  "row_id": 1000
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