# Test Script for Backend API

import requests
import json

# Configuration
API_URL = "http://localhost:8000"
API_KEY = "hvac_secure_api_key_2025"
HEADERS = {
    "X-API-Key": API_KEY,
    "Content-Type": "application/json"
}

def test_health():
    """Test health endpoint"""
    print("\n" + "="*70)
    print("Testing Health Endpoint")
    print("="*70)
    
    response = requests.get(f"{API_URL}/health")
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")

def test_info():
    """Test info endpoint"""
    print("\n" + "="*70)
    print("Testing Info Endpoint")
    print("="*70)
    
    response = requests.get(f"{API_URL}/info", headers=HEADERS)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")

def test_prediction():
    """Test prediction endpoint"""
    print("\n" + "="*70)
    print("Testing Prediction Endpoint")
    print("="*70)
    
    # Test with valid row_id
    data = {"row_id": 100}
    response = requests.post(f"{API_URL}/predict", headers=HEADERS, json=data)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")

def test_auth_failure():
    """Test authentication failure"""
    print("\n" + "="*70)
    print("Testing Authentication Failure")
    print("="*70)
    
    # Test without API key
    response = requests.get(f"{API_URL}/info")
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")

def test_history():
    """Test history endpoint"""
    print("\n" + "="*70)
    print("Testing History Endpoint")
    print("="*70)
    
    response = requests.get(f"{API_URL}/history?limit=5", headers=HEADERS)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")

if __name__ == "__main__":
    print("\n" + "="*70)
    print("HVAC LSTM Prediction API - Test Suite")
    print("="*70)
    print(f"API URL: {API_URL}")
    print(f"API Key: {API_KEY}")
    
    try:
        # Run tests
        test_health()
        test_info()
        test_prediction()
        test_auth_failure()
        test_history()
        
        print("\n" + "="*70)
        print("✓ All tests completed!")
        print("="*70 + "\n")
        
    except requests.exceptions.ConnectionError:
        print("\n✗ Error: Could not connect to API")
        print("Make sure the server is running: python backend/app.py")
    except Exception as e:
        print(f"\n✗ Error: {e}")
