# Diabetic Retinopathy Detection - Features Summary

## Overview
This application provides a comprehensive diabetic retinopathy (DR) detection and risk management system with three advanced features integrated into the core prediction pipeline.

---

## Feature A: Longitudinal Patient Tracking

### Purpose
Track individual patient records and maintain a complete history of DR classifications and risk assessments over time.

### Components
- **Database Table**: `patients`
  - `id`: Patient identifier
  - `name`: Full name
  - `dob`: Date of birth
  - `created_at`: Registration timestamp

- **Database Table**: `predictions`
  - Records each prediction with DR class, confidence, and risk data
  - Links to patient via `patient_id`
  - Ordered by prediction date for timeline view

### Routes
- **GET /patient/add**: Form to add new patient
- **POST /patient/add**: Submit patient data
- **GET /patient/<patient_id>/history**: View complete patient history with predictions timeline

### Functions
- `add_patient(patient_id, name, dob)`: Register a new patient
- `record_prediction(patient_id, dr_class, confidence, risk_data, image_path)`: Log a prediction
- `get_patient_history(patient_id)`: Retrieve patient info + all predictions as JSON

### UI Template
- `templates/patient_history.html`:
  - Timeline view of predictions with color-coded risk badges (low/moderate/high)
  - WOW.js animations for visual engagement
  - Patient information card
  - Update patient details form

### Test Results
```
[OK] Test patient added
[OK] Retrieved patient: John Doe, DOB: 1975-05-15
[OK] 3 predictions recorded
[OK] Patient has 3 predictions in history
[OK] First prediction: Mild DR, confidence: 92.0
```

---

## Feature B: Risk Calibration Framework

### Purpose
Allow clinical teams to upload patient cohort data (CSV format) to calibrate the DR progression risk model based on real-world outcomes.

### Components
- **Database Table**: `calibration_params`
  - `class_id`: DR severity class (0-4)
  - `class_name`: Human-readable class name
  - `annual_rate`: Empirical 2-step worsening rate per 12 months
  - `median_months`: Median time to 2-step progression
  - `updated_at`: Calibration timestamp

- **Default Progression Rates** (hardcoded fallback):
  - Healthy: 5% annual rate, 48 months to progression
  - Mild DR: 15% annual rate, 24 months to progression
  - Moderate DR: 25% annual rate, 16 months to progression
  - Proliferate DR: 35% annual rate, 12 months to progression
  - Severe DR: 2% annual rate, 120 months to progression

### Routes
- **GET /calibration/upload**: CSV upload interface
- **POST /calibration/upload**: Process and save calibration data

### Functions
- `upload_calibration_data(csv_file)`: Parse CSV and store calibration parameters

### CSV Format
```
class_name,annual_rate,median_months
Healthy,0.04,50
Mild DR,0.12,28
Moderate DR,0.28,14
Proliferate DR,0.38,11
Severe DR,0.01,130
```

### UI Template
- `templates/calibration.html`:
  - CSV file upload form
  - Format specification and requirements
  - Current default parameters table for reference
  - Success/error alert display

### Test Results
```
[OK] Calibration data processed
[OK] Result: True
```

---

## Feature C: Clinical Treatment Recommendations

### Purpose
Provide evidence-based treatment recommendations based on DR severity class and risk tier (low/moderate/high/very high).

### Components
- **Treatment Dictionary**: `TREATMENT_RECOMMENDATIONS`
  - 10 entries covering 5 DR classes × 2-3 risk tiers
  - Each entry specifies: action, frequency, and clinical details

### Treatment Matrix
| DR Class | Risk Level | Action | Frequency | Details |
|----------|-----------|--------|-----------|---------|
| Healthy | low | Monitor | Annually | Regular exams, glycemic control |
| Mild DR | low | Monitor | 6 months | Diabetic retinopathy monitoring |
| Mild DR | moderate | Monitor | 3 months | Closer follow-up |
| Moderate DR | low | Monitor | 4 months | Standard surveillance |
| Moderate DR | high | Initiate Treatment | 1-2 months | Anti-VEGF or laser photocoagulation |
| Proliferate DR | high | Urgent Treatment | Monthly | Immediate anti-VEGF/laser |
| Proliferate DR | very_high | Urgent Specialist Referral | Weekly | Retina specialist evaluation |
| Severe DR | high | Urgent Specialist Referral | Urgent | Comprehensive retinal assessment |
| Severe DR | very_high | Urgent Specialist Referral | Urgent | Possible vitrectomy consideration |

### Routes
- **GET /recommendations**: Display full treatment recommendation matrix
- **GET /recommendation/<dr_class>/<risk_level>**: JSON endpoint for specific recommendation

### Functions
- `get_treatment_recommendation(dr_class, risk_level)`: Lookup recommendation (with fallback)

### UI Template
- `templates/recommendations.html`:
  - Interactive recommendation table (class × risk level)
  - Clinical notes on treatment modalities (Anti-VEGF, laser, vitrectomy)
  - Risk stratification legend
  - Responsive Bootstrap layout with WOW animations

### Test Results
```
[OK] Loaded 10 treatment recommendations
[OK] Healthy / low: Monitor
[OK] Moderate DR / high: Initiate Treatment
[OK] Proliferate DR / high: Urgent Treatment
[OK] Recommendations page renders with table
[OK] /recommendation endpoint: {'recommendation': {'action': 'Initiate Treatment', ...}, 'status': 'ok'}
```

---

## Integration Points

### 1. Prediction Pipeline
- When users upload fundus images, the system:
  1. Classifies the image (top-3 predictions)
  2. Computes DR progression risk (6/12/24-month horizons)
  3. **[NEW]** Records prediction to patient history (if patient_id provided)
  4. **[NEW]** Looks up treatment recommendation based on class + risk tier
  5. Returns heatmap overlay + risk scores + recommendation

### 2. Risk Model
- `compute_risk_progression()` function:
  - Uses calibration parameters if available (from Feature B)
  - Falls back to default PROGRESSION_RATES if not calibrated
  - Computes exponential hazard model: P(progression) = 1 - exp(-rate * time)
  - Returns risk probabilities for 6/12/24 months + median time to 50% risk

### 3. UI Navigation
- All templates include navbar with links to:
  - Home (prediction upload)
  - Track Patient (Feature A)
  - Treatment Guide (Feature C)
  - Calibrate Risk (Feature B)

---

## Database Schema

### Table: patients
```sql
CREATE TABLE patients (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    dob TEXT,
    created_at TEXT
)
```

### Table: predictions
```sql
CREATE TABLE predictions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id TEXT,
    pred_date TEXT,
    dr_class TEXT,
    confidence REAL,
    risk_level TEXT,
    risk_24m REAL,
    time_to_progression REAL,
    image_path TEXT,
    FOREIGN KEY(patient_id) REFERENCES patients(id)
)
```

### Table: calibration_params
```sql
CREATE TABLE calibration_params (
    class_id INTEGER PRIMARY KEY,
    class_name TEXT,
    annual_rate REAL,
    median_months REAL,
    updated_at TEXT
)
```

---

## Testing Summary

All three features have been tested and verified:

### Feature A - Longitudinal Tracking
- [PASS] Patient registration
- [PASS] Prediction recording
- [PASS] History retrieval with complete data

### Feature B - Risk Calibration
- [PASS] CSV upload processing
- [PASS] Parameter storage
- [PASS] Database persistence

### Feature C - Treatment Recommendations
- [PASS] Lookup for 5 DR classes
- [PASS] Risk-based recommendation selection
- [PASS] Recommendations page rendering
- [PASS] JSON API endpoint

---

## Usage Examples

### Add a Patient and Track Predictions
```python
from main import add_patient, record_prediction

# Register patient
add_patient("P001", "Alice Smith", "1980-03-20")

# Record prediction after image upload
record_prediction("P001", "Moderate DR", 87.5, {
    'progression_risk_6m': 0.12,
    'progression_risk_12m': 0.22,
    'progression_risk_24m': 0.39,
    'risk_level': 'high'
}, "static/uploads/fundus_image.jpg")

# Retrieve full history
history = get_patient_history("P001")
# Returns: {
#   'id': 'P001',
#   'name': 'Alice Smith',
#   'dob': '1980-03-20',
#   'predictions': [...]
# }
```

### Get Treatment Recommendation
```python
from main import get_treatment_recommendation

rec = get_treatment_recommendation("Moderate DR", "high")
# Returns: {
#   'action': 'Initiate Treatment',
#   'frequency': 'Every 1-2 months',
#   'details': 'Anti-VEGF or laser photocoagulation recommended'
# }
```

### Calibrate Risk Model
```python
# Upload CSV from clinical cohort
# Expected columns: class_name, annual_rate, median_months
# This updates calibration_params table
# compute_risk_progression() will use these parameters
```

---

## Future Enhancements

1. **Integration with Electronic Health Records (EHR)**
   - FHIR API connectivity
   - HL7 messaging for lab results

2. **Advanced Analytics**
   - Cohort analysis dashboard
   - Prediction model performance metrics
   - Risk stratification curves

3. **Multi-Model Ensemble**
   - Combine multiple CNN architectures
   - Confidence scoring via ensemble disagreement

4. **Real-time Alerts**
   - Automated risk tier changes
   - Treatment recommendation updates
   - Patient follow-up reminders

5. **Mobile App**
   - Native iOS/Android for image capture
   - Offline prediction capability
   - Push notifications for follow-ups

---

## File Structure
```
main.py                          (873 lines) - Flask app + all features
templates/
  ├── home.html                  - Prediction upload + risk display
  ├── capture.html               - Mobile camera capture
  ├── patient_history.html        - Feature A: Longitudinal tracking UI
  ├── calibration.html            - Feature B: Risk calibration upload
  ├── recommendations.html        - Feature C: Treatment recommendation matrix
  ├── about.html
  ├── doctors.html
  └── ...
dr_tracking.db                   - SQLite database (created at app startup)
requirements.txt                 - Python dependencies
diabetic_Retina.h5              - Pre-trained Keras model (256×256 CNN)
```

---

## Configuration

### Environment Variables
- `SKIP_RETINA_CHECK`: Set to `true` to bypass fundus image validation (testing only)
- `MEAN_SAT_THRESHOLD`: Saturation threshold for retina detection (default: 25)
- `CIRCULARITY_MIN`: Minimum circularity ratio for retina circle (default: 0.12)
- `AREA_RATIO_MIN`: Minimum red area ratio (default: 0.02)
- `AREA_RATIO_MAX`: Maximum red area ratio (default: 0.95)
- `EDGE_CENTER_DIFF`: Edge vs. center brightness difference (default: 5)

### Default Risk Model Parameters
Located in main.py:
- `PROGRESSION_RATES`: Annual 2-step worsening rates (0.02–0.35)
- `TIME_TO_2_STEP_MONTHS`: Median progression time by class (12–120 months)

---

## Contact & Support
For questions or issues, refer to the application documentation or contact the development team.
