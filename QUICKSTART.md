# Quick Start Guide - HVAC LSTM Prediction System

## 🚀 Quick Setup (5 Steps)

### Step 1: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 2: Setup PostgreSQL Database
```sql
-- Connect to PostgreSQL and run:
CREATE DATABASE hvac_predictions;
```

Update `config/config.yaml` with your database credentials.

### Step 3: Train the Model
```bash
python train/train.py
```

This creates model files in `models/` directory:
- `lstm_model.h5`
- `scaler.pkl`
- `feature_columns.pkl`

### Step 4: Start the Backend Server
```bash
python backend/app.py
```

Server starts at: `http://localhost:8000`

### Step 5: Test the API
```bash
python test_api.py
```

---

## 🔧 Manual Testing

### Using cURL

```bash
# Health Check
curl http://localhost:8000/health

# Get System Info (requires API key)
curl -H "X-API-Key: hvac_secure_api_key_2025" http://localhost:8000/info

# Make Prediction (requires API key)
curl -X POST http://localhost:8000/predict \
  -H "X-API-Key: hvac_secure_api_key_2025" \
  -H "Content-Type: application/json" \
  -d "{\"row_id\": 100}"

# Get History (requires API key)
curl -H "X-API-Key: hvac_secure_api_key_2025" http://localhost:8000/history?limit=10
```

### Using Browser

1. Open: `http://localhost:8000/docs`
2. Click "Authorize" button
3. Enter API Key: `hvac_secure_api_key_2025`
4. Try the endpoints interactively!

---

## 📝 Common Row IDs for Testing

Valid row_id range: **60 to 15313**

Good test values:
- `100` - Early data
- `1000` - Mid data  
- `5000` - Later data
- `10000` - End data

---

## ⚙️ Configuration

Edit `config/config.yaml` to change:
- Model paths
- Database credentials
- API key
- Server settings

---

## 🐛 Troubleshooting

### Problem: Model not loading
**Solution:** Run `python train/train.py` first

### Problem: Database connection error
**Solution:** 
1. Check PostgreSQL is running
2. Verify credentials in `config/config.yaml`
3. Create database: `CREATE DATABASE hvac_predictions;`

### Problem: API key not working
**Solution:** Check API key in:
- Request header: `X-API-Key`
- Config file: `config/config.yaml`

### Problem: Row ID error
**Solution:** Use row_id between 60 and 15313

---

## 📊 Project Structure

```
Task/
├── backend/           # Backend API code
├── config/            # YAML configuration
├── data/              # CSV data files
├── models/            # Trained model artifacts
├── train/             # Training scripts
├── README.md          # Main documentation
├── DOCUMENTATION.md   # Technical docs
└── QUICKSTART.md      # This file
```

---

## 🎯 Next Steps

1. ✅ Test all endpoints
2. ✅ Review prediction accuracy
3. ✅ Check database records
4. ✅ Read full documentation
5. ✅ Customize configuration

---

## 📞 API Endpoints Summary

| Endpoint | Method | Auth | Description |
|----------|--------|------|-------------|
| `/` | GET | No | API information |
| `/health` | GET | No | Health check |
| `/info` | GET | Yes | System info |
| `/predict` | POST | Yes | Make prediction |
| `/history` | GET | Yes | Get history |

---

## ✅ Checklist

- [ ] Dependencies installed
- [ ] Database created
- [ ] Model trained
- [ ] Server running
- [ ] API tested
- [ ] Documentation read

---

**Ready to go! 🎉**
