#!/usr/bin/env python3
"""
Example Flask route using the advanced DR predictor
Add this to your main.py or use as reference
"""

# ============================================================================
# EXAMPLE 1: Simple Flask Route with Advanced Predictor
# ============================================================================

"""
from flask import Flask, request, jsonify
from advanced_dr_predictor import DRPredictor
from werkzeug.utils import secure_filename
import os

app = Flask(__name__)
UPLOAD_FOLDER = 'static/uploads/'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
dr_predictor = DRPredictor('diabetic_Retina.h5')

@app.route('/predict', methods=['POST'])
def predict():
    \"\"\"Upload image and get DR prediction.\"\"\"
    
    # Check if file is in request
    if 'file' not in request.files:
        return jsonify({'status': 'error', 'message': 'No file provided'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'status': 'error', 'message': 'No file selected'}), 400
    
    # Save file
    filename = secure_filename(file.filename)
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(filepath)
    
    # Predict
    result = dr_predictor.predict(filepath)
    
    # Return result
    return jsonify(result), 200 if result['status'] == 'ok' else 400

if __name__ == '__main__':
    app.run(debug=True)
"""

# ============================================================================
# EXAMPLE 2: Command-line Usage
# ============================================================================

"""
from advanced_dr_predictor import DRPredictor

# Initialize predictor
predictor = DRPredictor('diabetic_Retina.h5')

# Single image prediction
result = predictor.predict('path/to/image.jpg')

# Print results
print(f"Status: {result['status']}")
print(f"Class: {result.get('class', 'N/A')}")
print(f"Confidence: {result.get('confidence_pct', 'N/A')}")
print(f"Risk Level: {result.get('risk_level', 'N/A')}")

# All probabilities
if 'all_probabilities' in result:
    print("All predictions:")
    for cls, prob in result['all_probabilities'].items():
        print(f"  {cls}: {prob*100:.1f}%")

# Recommendation
if 'recommendation' in result:
    rec = result['recommendation']
    print(f"Recommendation: {rec.get('action')} (every {rec.get('frequency')})")
    print(f"Details: {rec.get('details')}")
"""

# ============================================================================
# EXAMPLE 3: Batch Processing
# ============================================================================

"""
from advanced_dr_predictor import DRPredictor
import pandas as pd

predictor = DRPredictor('diabetic_Retina.h5')

# Predict on directory of images
results = predictor.batch_predict('path/to/image/folder/')

# Create DataFrame for analysis
df = pd.DataFrame([
    {
        'image': r['image_name'],
        'prediction': r.get('class', 'N/A'),
        'confidence': r.get('confidence', 0),
        'risk': r.get('risk_level', 'N/A'),
        'status': r['status']
    }
    for r in results
])

print(df)
df.to_csv('predictions.csv', index=False)
"""

# ============================================================================
# EXAMPLE 4: Integration with existing Flask app (main.py)
# ============================================================================

"""
# In main.py, replace the process_and_predict function with:

from advanced_dr_predictor import DRPredictor

# Initialize at startup
dr_predictor = None

def get_dr_predictor():
    global dr_predictor
    if dr_predictor is None:
        dr_predictor = DRPredictor('diabetic_Retina.h5')
    return dr_predictor

def process_and_predict_new(image_path):
    \"\"\"Use advanced predictor.\"\"\"
    try:
        predictor = get_dr_predictor()
        result = predictor.predict(image_path)
        
        # Convert to Flask format if needed
        if result['status'] == 'ok':
            return {
                'status': 'ok',
                'aclass': result['class'],
                'ascore': result['confidence'] * 100,
                'message': f"DR Stage: {result['class']}",
                'risk_level': result.get('risk_level'),
                'recommendation': result.get('recommendation')
            }
        else:
            return result
    
    except Exception as e:
        return {
            'status': 'error',
            'message': f'Prediction error: {str(e)}'
        }
"""

# ============================================================================
# EXAMPLE 5: Test predictions on multiple images
# ============================================================================

"""
from advanced_dr_predictor import DRPredictor
from pathlib import Path
import os

predictor = DRPredictor('diabetic_Retina.h5')

# Test on different DR stages
kaggle_dir = 'diabetic_retinopathy_kaggle_data'
classes = ['Healthy', 'Mild DR', 'Moderate DR', 'Proliferate DR', 'Severe DR']

for class_name in classes:
    class_dir = os.path.join(kaggle_dir, class_name)
    if not os.path.exists(class_dir):
        continue
    
    images = list(Path(class_dir).glob('*.jpg'))[:2]  # Test 2 from each
    
    print(f"\\n{class_name}:")
    for img_path in images:
        result = predictor.predict(str(img_path), verbose=False)
        status = "✓" if result['class'] == class_name else "✗"
        print(f"  {status} Predicted: {result['class']} ({result['confidence_pct']})")
"""

# ============================================================================
# EXAMPLE 6: Error handling
# ============================================================================

"""
from advanced_dr_predictor import DRPredictor

predictor = DRPredictor('diabetic_Retina.h5')

test_cases = [
    'valid_image.jpg',           # Valid retinal image
    'not_retina.jpg',            # Not a fundus image
    'low_quality.jpg',           # Low confidence
    'missing_file.jpg',          # File doesn't exist
]

for test_file in test_cases:
    result = predictor.predict(test_file)
    
    print(f"File: {test_file}")
    print(f"  Status: {result['status']}")
    print(f"  Message: {result['message']}")
    
    if result['status'] == 'ok':
        print(f"  Class: {result['class']}")
        print(f"  Confidence: {result['confidence_pct']}")
    print()
"""

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def example_helper_functions():
    """Helper functions to use with DRPredictor."""
    
    from advanced_dr_predictor import DRPredictor
    import json
    
    predictor = DRPredictor('diabetic_Retina.h5')
    
    # Save predictions to JSON
    def save_predictions(image_paths, output_file):
        results = []
        for img_path in image_paths:
            result = predictor.predict(img_path, verbose=False)
            # Remove non-serializable objects
            result.pop('all_probabilities', None)
            results.append(result)
        
        with open(output_file, 'w') as f:
            json.dump(results, f, indent=2)
    
    # Get high-confidence predictions only
    def get_high_confidence(image_path, threshold=0.80):
        result = predictor.predict(image_path, verbose=False)
        
        if result['status'] == 'ok' and result['confidence'] >= threshold:
            return result
        else:
            return None
    
    # Generate report
    def generate_report(image_paths):
        results = [predictor.predict(p, verbose=False) for p in image_paths]
        
        total = len(results)
        successful = sum(1 for r in results if r['status'] == 'ok')
        uncertain = sum(1 for r in results if r['status'] == 'uncertain')
        errors = sum(1 for r in results if r['status'] == 'error')
        
        print(f"Prediction Report")
        print(f"  Total: {total}")
        print(f"  Successful: {successful}")
        print(f"  Uncertain: {uncertain}")
        print(f"  Errors: {errors}")
        print(f"  Success Rate: {successful/total*100:.1f}%")

# ============================================================================
# USAGE PATTERNS
# ============================================================================

"""
# Pattern 1: Simple Flask endpoint
@app.route('/api/predict', methods=['POST'])
def api_predict():
    file = request.files['image']
    filepath = save_uploaded_file(file)
    result = dr_predictor.predict(filepath)
    return jsonify(result)

# Pattern 2: Batch processing
all_predictions = dr_predictor.batch_predict('images_folder/')
export_to_csv(all_predictions)

# Pattern 3: Monitoring predictions
while True:
    image = get_next_image_from_camera()
    result = dr_predictor.predict(image)
    log_prediction(result)
    
    if result['risk_level'] in ['High', 'Very High']:
        send_alert(result)

# Pattern 4: Continuous integration
def validate_model():
    test_results = dr_predictor.batch_predict('test_images/')
    accuracy = calculate_accuracy(test_results)
    
    if accuracy >= 0.90:
        deploy_model()
    else:
        notify_error(f"Accuracy too low: {accuracy}")
"""

print("""
╔════════════════════════════════════════════════════════════════════════════╗
║                    ADVANCED DR PREDICTOR - EXAMPLES                        ║
╚════════════════════════════════════════════════════════════════════════════╝

This file shows examples of how to use the advanced_dr_predictor.py module.

QUICK START:
────────────

1. Simple prediction:
   from advanced_dr_predictor import DRPredictor
   predictor = DRPredictor('diabetic_Retina.h5')
   result = predictor.predict('image.jpg')
   print(result['class'])

2. Batch prediction:
   results = predictor.batch_predict('folder/')
   for r in results:
       print(f"{r['image_name']}: {r['class']}")

3. Flask integration:
   Add to main.py - imports already done
   Returns: status, class, confidence, risk_level, recommendations

KEY FEATURES:
─────────────

✓ Multi-stage validation (retina check, confidence, Healthy reclassification)
✓ No false Healthy classifications
✓ Risk assessment for each prediction
✓ Clinical recommendations
✓ Top-3 predictions with confidence
✓ Batch processing support
✓ Comprehensive error handling

RETURN VALUE STRUCTURE:
──────────────────────

{
    'status': 'ok' | 'uncertain' | 'not_retina' | 'error',
    'class': 'Healthy' | 'Mild DR' | 'Moderate DR' | 'Proliferate DR' | 'Severe DR',
    'confidence': 0.92,                    # 0-1 scale
    'confidence_pct': '92.3%',             # Percentage string
    'risk_level': 'High',                  # Risk assessment
    'top_predictions': [                   # Top-3 predictions
        {'class': 'Proliferate DR', 'confidence': 0.92},
        {'class': 'Moderate DR', 'confidence': 0.05},
        {'class': 'Severe DR', 'confidence': 0.03}
    ],
    'all_probabilities': {                 # All class probabilities
        'Healthy': 0.0,
        'Mild DR': 0.0,
        'Moderate DR': 0.05,
        'Proliferate DR': 0.92,
        'Severe DR': 0.03
    },
    'recommendation': {                    # Clinical recommendation
        'action': 'Urgent ophthalmology referral',
        'frequency': 'Within 2-4 days',
        'details': 'Anti-VEGF injections or panretinal...'
    },
    'message': 'Human-readable message'
}

Need help? Check these files:
─────────────────────────────
- advanced_dr_predictor.py       : Main implementation
- test_kaggle_predictions.py     : Testing examples
- KAGGLE_PREDICTIONS_GUIDE.md    : Complete guide
""")
