# HVAC LSTM Prediction System - Technical Documentation

## Table of Contents
1. [System Architecture](#system-architecture)
2. [Module Descriptions](#module-descriptions)
3. [Data Flow](#data-flow)
4. [API Specification](#api-specification)
5. [Database Design](#database-design)
6. [Security](#security)
7. [Deployment](#deployment)

---

## System Architecture

### Overview
The system follows a **modular, loosely-coupled architecture** with clear separation of concerns:

```
┌─────────────┐
│   Client    │
└──────┬──────┘
       │ HTTP Requests (with API Key)
       ↓
┌─────────────────────────────────┐
│      FastAPI Backend            │
│  ┌──────────────────────────┐  │
│  │  app.py (Main App)       │  │
│  └─────┬────────────────────┘  │
│        │                        │
│  ┌─────┴────────┐  ┌─────────┐ │
│  │   auth.py    │  │ db.py   │ │
│  │ (Auth Check) │  │ (DB)    │ │
│  └──────────────┘  └────┬────┘ │
│                         │       │
│  ┌──────────────────────┴────┐ │
│  │   model_adapter.py        │ │
│  │   (Model Operations)      │ │
│  └──────────────┬─────────────┘│
│                 │               │
│  ┌──────────────┴────────────┐ │
│  │   config_loader.py        │ │
│  │   (YAML Config)           │ │
│  └───────────────────────────┘ │
└─────────────────────────────────┘
         │              │
         ↓              ↓
   ┌─────────┐    ┌──────────┐
   │  Model  │    │PostgreSQL│
   │ Artifacts│    │ Database │
   └─────────┘    └──────────┘
```

### Design Principles

#### 1. Loose Coupling
- Each module has a single responsibility
- Modules communicate through well-defined interfaces
- Dependencies are injected, not hardcoded

#### 2. Configuration-Driven
- All settings in YAML file
- No hardcoded values
- Easy to modify without code changes

#### 3. Modularity
- Independent modules can be tested separately
- Easy to replace/upgrade individual components
- Clear separation between training and serving

---

## Module Descriptions

### 1. config_loader.py

**Purpose:** Load and manage configuration from YAML file

**Key Classes:**
- `ConfigLoader`: Singleton-like configuration manager

**Key Methods:**
```python
- __init__(config_path): Initialize with YAML file path
- _load_config(): Load YAML file into memory
- get(key, default): Get config value by dot-notation key
- get_model_config(): Get model-specific configuration
- get_database_config(): Get database configuration
- get_api_config(): Get API configuration
```

**Usage:**
```python
from backend.config_loader import config

model_path = config.get('model.model_path')
db_config = config.get_database_config()
```

**Design Pattern:** Singleton pattern for global configuration access

---

### 2. auth.py

**Purpose:** Handle API key authentication

**Key Components:**
- `api_key_header`: FastAPI Security scheme
- `verify_api_key()`: Dependency function for endpoint protection

**Authentication Flow:**
1. Extract API key from `X-API-Key` header
2. Compare with configured API key
3. Return 401 if missing, 403 if invalid
4. Allow request if valid

**Usage:**
```python
@app.get("/protected")
async def protected_endpoint(api_key: str = Depends(verify_api_key)):
    # API key is validated here
    return {"message": "Access granted"}
```

**Security Features:**
- Header-based authentication
- No API key in URL (more secure)
- Centralized authentication logic
- Easy to extend for JWT/OAuth

---

### 3. db.py

**Purpose:** Manage PostgreSQL database operations

**Key Classes:**
- `Database`: Handler for all database operations

**Key Methods:**
```python
- connect(): Establish connection to PostgreSQL
- disconnect(): Close database connection
- create_table(): Create predictions table if not exists
- insert_prediction(): Store prediction record
- get_all_predictions(limit): Retrieve prediction history
- get_prediction_by_id(id): Get specific prediction
```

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

**Design Decisions:**
- JSONB for flexible feature storage
- Timestamp tracking for audit trail
- API key stored for access tracking
- RealDictCursor for easy JSON serialization

---

### 4. model_adapter.py

**Purpose:** Load LSTM model and handle predictions

**Key Classes:**
- `ModelAdapter`: Wrapper for model operations

**Key Methods:**
```python
- load_model(): Load Keras model from H5 file
- load_test_data(): Load and preprocess CSV data
- get_sequence_from_row(row_id): Extract sequence for prediction
- predict(sequence): Make prediction on sequence
- predict_from_row(row_id): End-to-end prediction from row ID
- get_test_data_info(): Get metadata about test data
```

**Data Preprocessing Pipeline:**
1. Load CSV data
2. Convert datetime
3. Sort by time
4. Add time-based features:
   - hour, day_of_week, month
   - hour_sin, hour_cos (cyclical)
   - is_business_hours, is_weekend
5. Extract feature columns
6. Scale using fitted MinMaxScaler
7. Create sequence (60 time steps)
8. Predict and inverse transform

**Feature Engineering:**
- Cyclical encoding for time (sin/cos)
- Business hours indicator
- Weekend indicator
- Preserves temporal patterns

---

### 5. app.py

**Purpose:** FastAPI application with REST endpoints

**Key Endpoints:**

#### GET /
- Public endpoint
- Returns API information
- No authentication required

#### GET /health
- Health check endpoint
- Returns system status
- No authentication required

#### GET /info
- System information
- Requires authentication
- Returns model and data metadata

#### POST /predict
- Main prediction endpoint
- Requires authentication
- Accepts row_id in JSON body
- Returns prediction result
- Stores in database

#### GET /history
- Prediction history
- Requires authentication
- Returns stored predictions
- Supports pagination with limit

**Request/Response Models:**
```python
class PredictionRequest(BaseModel):
    row_id: int  # Must be >= 60

class PredictionResponse(BaseModel):
    success: bool
    message: str
    data: Optional[Dict[str, Any]]
    record_id: Optional[int]
    timestamp: str
```

**Lifecycle Hooks:**
- `startup_event()`: Initialize model, data, database
- `shutdown_event()`: Cleanup connections

---

## Data Flow

### Prediction Request Flow

```
1. Client sends POST /predict
   └── Headers: X-API-Key: xxx
   └── Body: {"row_id": 100}
       │
2. FastAPI receives request
   └── Validates request body (Pydantic)
       │
3. auth.verify_api_key() called
   └── Extracts API key from header
   └── Compares with config
   └── Returns 401/403 or allows
       │
4. predict() handler executes
   └── Calls model_adapter.predict_from_row(100)
       │
       ├── 4a. Extract sequence (rows 40-100)
       ├── 4b. Get input features (row 99)
       ├── 4c. Scale sequence
       ├── 4d. Reshape to (1, 60, 16)
       ├── 4e. Model inference
       ├── 4f. Inverse transform result
       └── 4g. Return prediction dict
       │
5. Store in database
   └── db.insert_prediction()
   └── Store input_features, result, timestamp, API key
   └── Return record_id
       │
6. Return response
   └── PredictionResponse with all data
   └── Status 200 OK
```

### Error Handling Flow

```
Error Occurs
    │
    ├── ValueError (invalid row_id)
    │   └── HTTPException 400 Bad Request
    │
    ├── Authentication Error
    │   └── HTTPException 401/403
    │
    ├── Database Error
    │   └── Log warning, continue without DB
    │
    └── Other Error
        └── HTTPException 500 Internal Server Error
```

---

## API Specification

### Authentication

**Method:** API Key in Header

**Header Name:** `X-API-Key`

**Example:**
```
X-API-Key: hvac_secure_api_key_2025
```

### Endpoints Detail

#### 1. Root - GET /

**Response:**
```json
{
  "message": "HVAC LSTM Prediction API",
  "version": "1.0.0",
  "endpoints": {
    "health": "/health",
    "predict": "/predict",
    "info": "/info",
    "history": "/history"
  },
  "authentication": "Required: X-API-Key header"
}
```

#### 2. Health Check - GET /health

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2025-11-15T10:30:00",
  "model_loaded": true,
  "database_connected": true
}
```

#### 3. Info - GET /info

**Auth:** Required

**Response:**
```json
{
  "success": true,
  "data": {
    "model_info": {
      "sequence_length": 60,
      "features": 16,
      "feature_names": ["ChWVlvCmd", "ChWVlvPos", ...]
    },
    "test_data_info": {
      "total_records": 15314,
      "valid_row_range": "60 to 15313",
      "date_range": "2025-01-29 to 2025-02-15"
    },
    "prediction_config": {
      "step_size": 1,
      "horizon": 1
    }
  }
}
```

#### 4. Predict - POST /predict

**Auth:** Required

**Request Body:**
```json
{
  "row_id": 100
}
```

**Response:**
```json
{
  "success": true,
  "message": "Prediction successful",
  "data": {
    "row_id": 100,
    "timestamp": "2025-01-29 16:00:00",
    "input_features": {
      "ChWVlvCmd": 14.07,
      "ChWVlvPos": 14.4,
      ...
    },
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

**Error Responses:**

400 Bad Request:
```json
{
  "detail": "Row ID must be >= 60"
}
```

401 Unauthorized:
```json
{
  "detail": "API Key is missing. Please provide X-API-Key in header."
}
```

403 Forbidden:
```json
{
  "detail": "Invalid API Key"
}
```

#### 5. History - GET /history?limit=100

**Auth:** Required

**Query Parameters:**
- `limit` (optional): Number of records (default: 100)

**Response:**
```json
{
  "success": true,
  "count": 10,
  "data": [
    {
      "id": 1,
      "timestamp": "2025-11-15T10:30:00",
      "row_id": 100,
      "input_features": {...},
      "prediction_result": {...},
      "api_key": "hvac_secure_api_key_2025",
      "created_at": "2025-11-15T10:30:00"
    },
    ...
  ]
}
```

---

## Database Design

### Schema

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

### Indexes (Recommended)

```sql
-- Index on timestamp for time-based queries
CREATE INDEX idx_predictions_timestamp ON predictions(timestamp);

-- Index on created_at for sorting
CREATE INDEX idx_predictions_created_at ON predictions(created_at DESC);

-- Index on api_key for access tracking
CREATE INDEX idx_predictions_api_key ON predictions(api_key);
```

### JSONB Benefits
1. **Flexibility**: Store varying feature sets
2. **Queryable**: Can query inside JSON
3. **Performance**: Indexed searches possible
4. **Schema evolution**: Easy to add features

---

## Security

### Authentication
- **Type:** API Key
- **Transmission:** HTTP Header (not URL)
- **Storage:** Configuration file
- **Validation:** Every protected endpoint

### Security Best Practices Implemented
1. ✅ API key not in URLs
2. ✅ Authentication on all sensitive endpoints
3. ✅ Database credentials in config (not code)
4. ✅ SQL injection prevention (parameterized queries)
5. ✅ Error messages don't leak sensitive info

### Recommended Enhancements
1. Use environment variables for secrets
2. Implement JWT tokens with expiration
3. Add rate limiting
4. Enable HTTPS/TLS
5. Implement API key rotation
6. Add request logging

---

## Deployment

### Local Development
```bash
# Install dependencies
pip install -r requirements.txt

# Train model
python train/train.py

# Start server
python backend/app.py
```

### Production Deployment

#### Using Gunicorn
```bash
gunicorn backend.app:app \
  --workers 4 \
  --worker-class uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:8000
```

#### Using Docker (Future)
```dockerfile
FROM python:3.9-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["uvicorn", "backend.app:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Environment Variables
```bash
export DB_HOST=localhost
export DB_USER=postgres
export DB_PASSWORD=secure_password
export API_KEY=production_api_key
```

### Monitoring
- Health endpoint: `/health`
- Logs: Application logs
- Database: Monitor connections and query performance
- API: Track response times

---

## Summary

This system demonstrates:
1. ✅ **Modularity**: Clear module separation
2. ✅ **Loose Coupling**: Independent components
3. ✅ **Configuration**: YAML-driven settings
4. ✅ **Authentication**: API key security
5. ✅ **Database Integration**: PostgreSQL storage
6. ✅ **REST API**: Clean endpoint design
7. ✅ **LSTM Model**: Time series prediction
8. ✅ **Professional Structure**: Production-ready code

The architecture is scalable, maintainable, and follows industry best practices.
