"""
FastAPI Backend Application
Main application with prediction endpoint
"""

from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import datetime
from backend.auth import verify_api_key
# from backend.db import db  # Commented out - DB not required
from backend.model_adapter import model_adapter
from backend.config_loader import config
import os


# Pydantic models for request/response
class PredictionRequest(BaseModel):
    """Request model for prediction endpoint"""
    row_id: int = Field(..., description="Row ID from test data", ge=60)


class PredictionResponse(BaseModel):
    """Response model for prediction endpoint"""
    success: bool
    message: str
    data: Optional[Dict[str, Any]] = None
    record_id: Optional[int] = None
    timestamp: str


class HealthResponse(BaseModel):
    """Response model for health check"""
    status: str
    timestamp: str
    model_loaded: bool
    database_connected: bool


# Initialize FastAPI app
app = FastAPI(
    title="HVAC LSTM Prediction API",
    description="API for predicting office temperature using LSTM model",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Startup event
@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    print("\n" + "="*70)
    print("Starting HVAC LSTM Prediction API")
    print("="*70)
    
    # Load model (if configured to load and available)
    if config.get('api.load_model', True):
        try:
            model_adapter.load_model()
        except Exception as e:
            # If dependencies like TensorFlow are missing or model files are not present,
            # we log and continue so the backend remains available.
            print(f"Warning: Model failed to load: {e}")
            print("Predictions will be unavailable until the model is loaded")
    
    # Load test data
    model_adapter.load_test_data()
    
    # Connect to database
    # try:
    #     db.connect()
    #     db.create_table()
    # except Exception as e:
    #     print(f"Warning: Database not available - {e}")
    #     print("Predictions will not be stored in database")
    
    print("="*70)
    print("✓ API is ready to receive requests")
    print("="*70 + "\n")


# Shutdown event
@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    # try:
    #     db.disconnect()
    # except:
    #     pass
    print("\n✓ API shutdown complete\n")


# Root endpoint
@app.get("/", tags=["General"])
async def root():
    """API information endpoint"""
    return {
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


# Health check endpoint
@app.get("/health", response_model=HealthResponse, tags=["General"])
async def health_check():
    """Health check endpoint"""
    model_loaded = model_adapter.model is not None
    # db_connected = db.connection is not None and not db.connection.closed
    db_connected = False  # Database disabled
    
    return HealthResponse(
        status="healthy" if model_loaded else "degraded",
        timestamp=datetime.now().isoformat(),
        model_loaded=model_loaded,
        database_connected=db_connected
    )


# Info endpoint
@app.get("/info", tags=["General"])
async def get_info(api_key: str = Depends(verify_api_key)):
    """Get information about the system"""
    test_data_info = model_adapter.get_test_data_info()
    
    return {
        "success": True,
        "data": {
            "model_info": {
                "sequence_length": model_adapter.sequence_length,
                "features": len(model_adapter.feature_columns),
                "feature_names": model_adapter.feature_columns
            },
            "test_data_info": test_data_info,
            "prediction_config": config.get_prediction_config()
        }
    }


# Prediction endpoint
@app.post("/predict", response_model=PredictionResponse, tags=["Prediction"])
async def predict(
    request: PredictionRequest,
    api_key: str = Depends(verify_api_key)
):
    """
    Make prediction for given row ID
    
    Args:
        request: Prediction request with row_id
        api_key: API key from header (verified by dependency)
        
    Returns:
        Prediction result
    """
    try:
        # Make prediction
        result = model_adapter.predict_from_row(request.row_id)
        
        # Store in database
        record_id = None
        # try:
        #     record_id = db.insert_prediction(
        #         row_id=request.row_id,
        #         input_features=result['input_features'],
        #         prediction_result=result['prediction'],
        #         api_key=api_key
        #     )
        # except Exception as db_error:
        #     print(f"Warning: Could not store prediction in database - {db_error}")
        
        return PredictionResponse(
            success=True,
            message="Prediction successful",
            data=result,
            record_id=record_id,
            timestamp=datetime.now().isoformat()
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Prediction failed: {str(e)}"
        )


# History endpoint
@app.get("/history", tags=["Prediction"])
async def get_history(
    limit: int = 100,
    api_key: str = Depends(verify_api_key)
):
    """
    Get prediction history from database
    
    Args:
        limit: Maximum number of records to retrieve
        api_key: API key from header (verified by dependency)
        
    Returns:
        List of prediction records
    """
    # Database disabled - return empty history
    return {
        "success": True,
        "count": 0,
        "data": [],
        "message": "Database not enabled - history unavailable"
    }
    # try:
    #     predictions = db.get_all_predictions(limit=limit)
    #     return {
    #         "success": True,
    #         "count": len(predictions),
    #         "data": predictions
    #     }
    # except Exception as e:
    #     raise HTTPException(
    #         status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
    #         detail=f"Failed to retrieve history: {str(e)}"
    #     )


# Run the application
if __name__ == "__main__":
    import uvicorn
    
    api_config = config.get_api_config()
    uvicorn.run(
        "backend.app:app",
        host=api_config.get('host', '0.0.0.0'),
        port=api_config.get('port', 8000),
        reload=config.get('server.reload', False)
    )
