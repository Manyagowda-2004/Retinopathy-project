# Diabetic Retinopathy Detection System - Deployment Guide

## Quick Start

### 1. Installation
```bash
# Install dependencies
pip install -r requirements.txt

# Verify installation
python -c "from main import app; print('OK')"
```

### 2. Run the Application
```bash
# Start Flask server (development)
python main.py

# Server runs on http://127.0.0.1:5000
```

### 3. Access the Application
- **Web Interface**: http://localhost:5000
- **Home (Prediction)**: Upload fundus images for DR classification
- **Track Patient**: Register and track patient prediction history
- **Treatment Guide**: View evidence-based treatment recommendations
- **Calibrate Risk**: Upload cohort data to calibrate risk model

---

## Features Overview

### Feature A: Longitudinal Patient Tracking
- Register patients in the system
- Maintain complete prediction history with timestamps
- View patient profiles with DR classification timeline
- **URL**: `/patient/add` (form), `/patient/<id>/history` (history)

### Feature B: Risk Calibration
- Upload CSV files with clinical cohort data
- Automatically update DR progression risk model
- CSV Format: `class_name, annual_rate, median_months`
- **URL**: `/calibration/upload`

### Feature C: Treatment Recommendations
- Lookup clinical recommendations based on DR class and risk tier
- 10 treatment scenarios covering 5 DR severity levels
- Evidence-based actions (Monitor, Initiate Treatment, Urgent Referral)
- **URL**: `/recommendations`, `/recommendation/<class>/<risk_level>` (API)

---

## System Components

### Core Files
- `main.py` - Flask application with all routes and business logic (900+ lines)
- `requirements.txt` - Python package dependencies
- `diabetic_Retina.h5` - Pre-trained Keras CNN model (256×256 input, 5 classes)
- `dr_tracking.db` - SQLite database (auto-created)

### Templates
- `home.html` - Main prediction upload interface
- `patient_history.html` - Patient tracking timeline view
- `calibration.html` - CSV upload interface
- `recommendations.html` - Treatment recommendation matrix
- `capture.html` - Mobile camera capture interface

### Static Assets
- Bootstrap CSS, jQuery, Animate.css, WOW.js for animations
- Gradient CAM heatmap images stored in `static/uploads/`

---

## API Endpoints

### Prediction
- **POST** `/process_and_predict` - Upload image for classification (returns top-3 predictions, heatmap, risk scores)

### Patient Tracking (Feature A)
- **GET** `/patient/add` - Patient registration form
- **POST** `/patient/add` - Submit patient data
- **GET** `/patient/<patient_id>/history` - View patient history

### Risk Calibration (Feature B)
- **GET** `/calibration/upload` - CSV upload form
- **POST** `/calibration/upload` - Process calibration file

### Treatment Recommendations (Feature C)
- **GET** `/recommendations` - Display all recommendations
- **GET** `/recommendation/<dr_class>/<risk_level>` - JSON API endpoint

---

## Database Schema

### patients table
```sql
id (TEXT PRIMARY KEY), name, dob, created_at
```

### predictions table
```sql
id (AUTO), patient_id, pred_date, dr_class, confidence, 
risk_level, risk_24m, time_to_progression, image_path
```

### calibration_params table
```sql
class_id (PRIMARY KEY), class_name, annual_rate, median_months, updated_at
```

---

## Configuration

### Environment Variables
```bash
# Skip fundus image validation (testing only)
set SKIP_RETINA_CHECK=true

# Adjust retina detection sensitivity
set MEAN_SAT_THRESHOLD=25
set CIRCULARITY_MIN=0.12
set AREA_RATIO_MIN=0.02
```

### Model Parameters
Editable in `main.py`:
- `PROGRESSION_RATES` - Annual 2-step worsening rates per DR class
- `TIME_TO_2_STEP_MONTHS` - Median progression time
- `CONFIDENCE_THRESHOLD` - Minimum prediction confidence (default: 0.60)
- `TREATMENT_RECOMMENDATIONS` - Lookup table for recommendations

---

## Testing

### Run Full System Test
```python
python -c "
import os, sys, tempfile
sys.path.insert(0, '.')
os.remove('dr_tracking.db') if os.path.exists('dr_tracking.db') else None

from main import *

init_db()

# Feature A Test
add_patient('PT_001', 'Test Patient', '1980-01-01')
record_prediction('PT_001', 'Moderate DR', 85.0, {
    'progression_risk_6m': 0.10,
    'progression_risk_12m': 0.20,
    'progression_risk_24m': 0.35,
    'risk_level': 'moderate'
}, 'test.jpg')
print('[PASS] Feature A')

# Feature B Test
import csv
with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
    f.write('class_name,annual_rate,median_months\nHealthy,0.05,48\n')
    f.flush()
    with open(f.name, 'rb') as cf:
        upload_calibration_data(cf)
print('[PASS] Feature B')

# Feature C Test
print(f'[PASS] Feature C: {get_treatment_recommendation(\"Moderate DR\", \"high\")[\"action\"]}')
"
```

---

## Performance Notes

- **Image Processing**: ~1-2 seconds per image (including heatmap generation)
- **Model Inference**: ~500ms for top-3 predictions
- **Database**: SQLite sufficient for ~10,000 patient records
- **Memory**: ~500MB for loaded Keras model

---

## Common Issues

### Image Rejected as Non-Retina
- **Solution**: Adjust `CIRCULARITY_MIN` to 0.08 or set `SKIP_RETINA_CHECK=true`

### Database Locked
- **Solution**: Delete `dr_tracking.db` and restart (creates fresh database)

### Model Not Found
- **Solution**: Ensure `diabetic_Retina.h5` exists in project root

### Port Already in Use
- **Solution**: Change port in `main.py` line `app.run(port=5001)` or kill process on port 5000

---

## Next Steps for Production

1. **Security**
   - Move credentials to environment variables
   - Add user authentication (Flask-Login)
   - Implement HTTPS/SSL

2. **Scaling**
   - Move SQLite to PostgreSQL
   - Deploy with Gunicorn/uWSGI
   - Add caching layer (Redis)

3. **Monitoring**
   - Add logging (Python logging module)
   - Model performance tracking
   - Patient outcome tracking

4. **Integration**
   - EHR system integration (FHIR API)
   - DICOM image support
   - HL7 messaging for lab results

---

## Support & Documentation
Refer to `FEATURES_SUMMARY.md` for detailed feature documentation.
