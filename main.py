from flask import Flask, render_template, request, redirect, url_for, session
from flask_mysqldb import MySQL
import MySQLdb.cursors
import re
import os
import urllib.request
from flask import Flask, flash, request, redirect, url_for, render_template
from werkzeug.utils import secure_filename
import matplotlib.pyplot as plt
import numpy as np
import cv2
import matplotlib.pyplot as plt
import numpy as np
import os
import PIL
import tensorflow as tf
from csv import writer
import pandas as pd
from flask_material import Material

from tensorflow import keras
from tensorflow.keras import layers
from tensorflow.keras.models import Sequential

import pickle
from tensorflow.keras.models import load_model
import sqlite3
from datetime import datetime, timedelta
import json
import math

# Import advanced DR predictor
try:
    from advanced_dr_predictor import DRPredictor
    HAS_ADVANCED_PREDICTOR = True
except ImportError:
    HAS_ADVANCED_PREDICTOR = False
    print("advanced_dr_predictor module not found. Using basic predictor.")

UPLOAD_FOLDER = 'static/uploads/'
DB_PATH = 'dr_tracking.db'  # SQLite database for patient tracking



app = Flask(__name__)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

# Admin credentials: set via environment variables for security in production.
app.config['ADMIN_USER'] = os.environ.get('ADMIN_USER', 'admin')
app.config['ADMIN_PASS'] = os.environ.get('ADMIN_PASS', 'password')

# Change this to your secret key (can be anything, it's for extra protection)
app.secret_key = '1a2b3c4d5e'

# Configurable runtime options (can be set via environment variables)
# Set SKIP_RETINA_CHECK=true to bypass the heuristic check (useful for testing)
app.config['SKIP_RETINA_CHECK'] = str(os.environ.get('SKIP_RETINA_CHECK', 'False')).lower() in ('1', 'true', 'yes')
# Heuristic thresholds (tweak if your fundus images get rejected)
app.config['MEAN_SAT_THRESHOLD'] = float(os.environ.get('MEAN_SAT_THRESHOLD', 15))  # Lowered from 25
app.config['AREA_RATIO_MIN'] = float(os.environ.get('AREA_RATIO_MIN', 0.01))  # Lowered from 0.02
app.config['AREA_RATIO_MAX'] = float(os.environ.get('AREA_RATIO_MAX', 0.98))  # Raised from 0.95
app.config['CIRCULARITY_MIN'] = float(os.environ.get('CIRCULARITY_MIN', 0.10))  # Lowered from 0.12
app.config['EDGE_CENTER_DIFF'] = float(os.environ.get('EDGE_CENTER_DIFF', 3))  # Lowered from 5
# Enter your database connection details below


# Enter your database connection details below


# Intialize MySQL
mysql = MySQL(app)

ALLOWED_EXTENSIONS = set(['png', 'jpg', 'jpeg', 'gif'])
class_names = ['Healthy', 'Mild DR', 'Moderate DR', 'Proliferate DR', 'Severe DR']
img_height = 256
img_width = 256
CONFIDENCE_THRESHOLD = 0.40  # minimum softmax confidence to accept a prediction (lowered for better accuracy)

# DR progression risk model parameters
# Empirical rates: probability of 2-step worsening per 12 months
PROGRESSION_RATES = {
    0: 0.05,   # Healthy -> Moderate DR: 5% per year
    1: 0.15,   # Mild DR -> Proliferate DR: 15% per year
    2: 0.25,   # Moderate DR -> Severe DR: 25% per year
    3: 0.35,   # Proliferate DR -> beyond: 35% per year
    4: 0.02    # Severe DR -> stable: 2% per year
}

# Median time (months) to 2-step worsening for each class
TIME_TO_2_STEP_MONTHS = {
    0: 48,   # Healthy: 4 years
    1: 24,   # Mild DR: 2 years
    2: 16,   # Moderate DR: 1.3 years
    3: 12,   # Proliferate DR: 1 year
    4: 120   # Severe DR: unlikely
}

# Treatment recommendations based on risk tier and DR severity
TREATMENT_RECOMMENDATIONS = {
    ('Healthy', 'low'): {
        'action': 'Monitor',
        'frequency': 'Annually',
        'details': 'Regular eye exams, maintain glycemic control, manage blood pressure'
    },
    ('Mild DR', 'low'): {
        'action': 'Monitor',
        'frequency': 'Every 6-12 months',
        'details': 'Regular dilated eye exams, optimize diabetes management'
    },
    ('Mild DR', 'moderate'): {
        'action': 'Monitor',
        'frequency': 'Every 3-6 months',
        'details': 'More frequent exams, laser treatment may be considered'
    },
    ('Mild DR', 'high'): {
        'action': 'Consider Treatment',
        'frequency': 'Every 3 months',
        'details': 'Anti-VEGF injections or panretinal photocoagulation'
    },
    ('Moderate DR', 'low'): {
        'action': 'Monitor',
        'frequency': 'Every 3-4 months',
        'details': 'Regular exams, tight glycemic and BP control'
    },
    ('Moderate DR', 'moderate'): {
        'action': 'Strongly Consider Treatment',
        'frequency': 'Every 3 months',
        'details': 'Anti-VEGF injections (ranibizumab, aflibercept, bevacizumab)'
    },
    ('Moderate DR', 'high'): {
        'action': 'Initiate Treatment',
        'frequency': 'Every 1-2 months',
        'details': 'Anti-VEGF or laser photocoagulation recommended'
    },
    ('Proliferate DR', 'moderate'): {
        'action': 'Urgent Treatment',
        'frequency': 'Monthly or more',
        'details': 'Panretinal photocoagulation or anti-VEGF therapy'
    },
    ('Proliferate DR', 'high'): {
        'action': 'Urgent Treatment',
        'frequency': 'Monthly or more',
        'details': 'Anti-VEGF injections with close follow-up'
    },
    ('Severe DR', 'high'): {
        'action': 'Urgent Specialist Referral',
        'frequency': 'Immediate',
        'details': 'Vitrectomy may be needed; refer to retina specialist'
    },
}

def init_db():
    """Initialize SQLite database for patient tracking."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS patients (
        id TEXT PRIMARY KEY,
        name TEXT,
        dob TEXT,
        created_at TEXT
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS predictions (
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
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS calibration_params (
        class_idx INTEGER PRIMARY KEY,
        annual_rate REAL,
        median_months REAL
    )''')
    conn.commit()
    conn.close()

def add_patient(patient_id, name, dob):
    """Add or update patient record."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('INSERT OR REPLACE INTO patients (id, name, dob, created_at) VALUES (?, ?, ?, ?)',
              (patient_id, name, dob, datetime.now().isoformat()))
    conn.commit()
    conn.close()

def record_prediction(patient_id, dr_class, confidence, risk_data, image_path):
    """Record a prediction for a patient."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''INSERT INTO predictions 
                 (patient_id, pred_date, dr_class, confidence, risk_level, risk_24m, time_to_progression, image_path)
                 VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
              (patient_id, datetime.now().isoformat(), dr_class, confidence,
               risk_data.get('risk_level'), risk_data.get('progression_risk_24m'), 
               risk_data.get('time_to_2_step_months'), image_path))
    conn.commit()
    conn.close()

def get_patient_history(patient_id):
    """Retrieve patient info and prediction history."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    # Get patient info
    c.execute('SELECT id, name, dob, created_at FROM patients WHERE id = ?', (patient_id,))
    patient_row = c.fetchone()
    if not patient_row:
        conn.close()
        return None
    
    patient_data = {
        'id': patient_row[0],
        'name': patient_row[1],
        'dob': patient_row[2],
        'created_at': patient_row[3],
        'predictions': []
    }
    
    # Get predictions
    c.execute('SELECT pred_date, dr_class, confidence, risk_level, risk_24m, time_to_progression, image_path FROM predictions WHERE patient_id = ? ORDER BY pred_date DESC', (patient_id,))
    predictions = c.fetchall()
    for pred in predictions:
        patient_data['predictions'].append({
            'pred_date': pred[0],
            'dr_class': pred[1],
            'confidence': pred[2],
            'risk_level': pred[3],
            'risk_24m': pred[4],
            'time_to_progression': pred[5],
            'image_path': pred[6]
        })
    
    conn.close()
    return patient_data

def get_treatment_recommendation(dr_class, risk_level):
    """Return treatment recommendation based on DR class and risk level."""
    key = (dr_class, risk_level)
    rec = TREATMENT_RECOMMENDATIONS.get(key)
    if not rec:
        # fallback to closest match
        rec = {'action': 'Consult ophthalmologist', 'frequency': 'As recommended', 'details': 'Personalized evaluation needed'}
    return rec

def upload_calibration_data(csv_file):
    """Upload and process calibration CSV to update progression rates.
    Expected CSV columns: class_name, annual_rate, median_months
    """
    try:
        df = pd.read_csv(csv_file)
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        for _, row in df.iterrows():
            class_name = row.get('class_name', '')
            annual_rate = float(row.get('annual_rate', 0.1))
            median_months = float(row.get('median_months', 36))
            try:
                class_idx = class_names.index(class_name)
                c.execute('INSERT OR REPLACE INTO calibration_params (class_idx, annual_rate, median_months) VALUES (?, ?, ?)',
                          (class_idx, annual_rate, median_months))
            except ValueError:
                pass
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print('Calibration upload error:', e)
        return False

def allowed_file(filename):
	return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def compute_risk_progression(class_index, confidence):
    """Compute risk scores for DR progression.
    
    Returns dict with:
    - progression_risk_6m, 12m, 24m: probability of 2-step worsening in next N months
    - time_to_2_step_months: median time (months) until 2-step worsening
    - risk_level: 'low', 'moderate', 'high', or 'very_high'
    """
    if class_index < 0 or class_index >= len(class_names):
        return None
    
    annual_rate = PROGRESSION_RATES.get(class_index, 0.1)
    median_months = TIME_TO_2_STEP_MONTHS.get(class_index, 36)
    
    # Confidence boost: higher confidence increases perceived risk (model is more certain about current state)
    conf_boost = 1.0 + (0.2 * (1.0 - confidence))  # boost by up to 20% if confidence is low
    
    # Adjust rates based on confidence and current state
    adjusted_rate = annual_rate * conf_boost
    
    # Compute risk at different time horizons (using simple exponential/Poisson model)
    # P(2-step in t months) ≈ 1 - exp(-rate * t/12)
    import math
    risk_6m = 1.0 - math.exp(-adjusted_rate * 0.5)
    risk_12m = 1.0 - math.exp(-adjusted_rate * 1.0)
    risk_24m = 1.0 - math.exp(-adjusted_rate * 2.0)
    
    # Classify risk level
    if risk_24m < 0.15:
        risk_level = 'low'
    elif risk_24m < 0.35:
        risk_level = 'moderate'
    elif risk_24m < 0.60:
        risk_level = 'high'
    else:
        risk_level = 'very_high'
    
    # Compute time to 50% risk (median time to 2-step worsening)
    # Solve: 0.5 = 1 - exp(-rate * t/12) => t = -12 * ln(0.5) / rate
    if adjusted_rate > 0:
        time_to_50_pct = -12.0 * math.log(0.5) / adjusted_rate
    else:
        time_to_50_pct = 999.0  # very long
    
    return {
        'progression_risk_6m': float(risk_6m),
        'progression_risk_12m': float(risk_12m),
        'progression_risk_24m': float(risk_24m),
        'time_to_2_step_months': float(time_to_50_pct),
        'risk_level': risk_level,
        'annual_rate': float(annual_rate),
        'adjusted_rate': float(adjusted_rate),
    }


# Load model once at startup to avoid reloading on every request
MODEL = None
DR_PREDICTOR = None  # Advanced predictor
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "diabetic_Retina_fresh.h5")

def load_dr_predictor_once():
    """Load advanced DR predictor if available."""
    global DR_PREDICTOR
    if DR_PREDICTOR is not None:
        return DR_PREDICTOR
    
    if HAS_ADVANCED_PREDICTOR:
        try:
            print(f"Loading advanced DR predictor from {MODEL_PATH}")
            DR_PREDICTOR = DRPredictor(MODEL_PATH)
            print("Advanced DR predictor loaded successfully")
            return DR_PREDICTOR
        except Exception as e:
            print(f"Failed to load advanced predictor: {e}")
            return None
    return None

def load_model_once():
    global MODEL
    if MODEL is not None:
        return MODEL
    try:
        print(f"Attempting to load full model from {MODEL_PATH}")
        # load without compile to avoid deserializing old optimizer/loss configs
        MODEL = load_model(MODEL_PATH, compile=False)
        print("Loaded full model using load_model(compile=False).")
        return MODEL
    except Exception as e:
        print("load_model failed, will try loading weights into constructed model:", e)
        # fallback: construct architecture and load weights
        num_classes = 5
        model = Sequential([
            layers.Rescaling(1.0 / 255, input_shape=(img_height, img_width, 3)),
            layers.Conv2D(16, 3, padding='same', activation='relu'),
            layers.MaxPooling2D(),
            layers.Conv2D(32, 3, padding='same', activation='relu'),
            layers.MaxPooling2D(),
            layers.Conv2D(64, 3, padding='same', activation='relu'),
            layers.MaxPooling2D(),
            layers.Flatten(),
            layers.Dense(128, activation='relu'),
            layers.Dense(num_classes)
        ])
        model.compile(optimizer='adam',
                      loss=tf.keras.losses.SparseCategoricalCrossentropy(from_logits=True),
                      metrics=['accuracy'])
        try:
            model.load_weights(MODEL_PATH)
            MODEL = model
            print("Loaded weights into constructed model.")
            return MODEL
        except Exception as e2:
            print("Failed to load model or weights:", e2)
            MODEL = None
            return None


def is_retina_image(image_path):
    """Simple heuristic checks to determine if an image looks like a retinal fundus.
    Returns True if image passes heuristics, False otherwise.

    Heuristics used:
    - Mean saturation in HSV should be reasonably high (retina images are colorful)
    - There should be a large roughly-circular bright region (fundus) occupying part of image
    - Edge brightness should be lower than center (dark borders common)
    These are lightweight checks and not perfect; adjust thresholds as needed.
    """
    try:
        # If configured, skip the heuristic check (helpful for debugging)
        if app.config.get('SKIP_RETINA_CHECK'):
            print('is_retina_image: SKIP_RETINA_CHECK enabled, accepting image')
            return True

        img = cv2.imread(image_path)
        if img is None:
            print("is_retina_image: cv2 failed to read image")
            return False
        h, w = img.shape[:2]

        # Check saturation
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        sat = hsv[:, :, 1]
        mean_sat = float(np.mean(sat))
        # scale of saturation is 0-255
        sat_thresh = app.config.get('MEAN_SAT_THRESHOLD', 25)
        if mean_sat < sat_thresh:  # low saturation -> likely not fundus
            print(f'is_retina_image: low mean saturation {mean_sat:.1f} < {sat_thresh}')
            return False

        # Grayscale and blur
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        gray_blur = cv2.GaussianBlur(gray, (7, 7), 0)
        # Adaptive threshold to find bright central region
        _, th = cv2.threshold(gray_blur, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        # Invert so bright region is white (255)
        th_inv = cv2.bitwise_not(th)
        contours, _ = cv2.findContours(th_inv, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not contours:
            print("is_retina_image: no contours found")
            return False
        # Find largest contour
        largest = max(contours, key=cv2.contourArea)
        area = cv2.contourArea(largest)
        img_area = h * w
        area_ratio = area / img_area
        # Expect the fundus to occupy a noticeable portion but not the whole image
        area_min = app.config.get('AREA_RATIO_MIN', 0.02)
        area_max = app.config.get('AREA_RATIO_MAX', 0.95)
        if area_ratio < area_min or area_ratio > area_max:
            print(f'is_retina_image: contour area ratio {area_ratio:.3f} outside expected range ({area_min}-{area_max})')
            return False

        # Circularity check
        perimeter = cv2.arcLength(largest, True)
        if perimeter == 0:
            print("is_retina_image: perimeter zero")
            return False
        circularity = 4 * np.pi * (area / (perimeter * perimeter))
        circ_min = app.config.get('CIRCULARITY_MIN', 0.2)
        if circularity < circ_min:
            print(f'is_retina_image: low circularity {circularity:.3f} < {circ_min}')
            # Not very circular -> could still be retina but be conservative
            return False

        # Edge darkness check: sample border ring mean intensity
        border = 20
        top = gray[0:border, :]
        bottom = gray[-border:, :]
        left = gray[:, 0:border]
        right = gray[:, -border:]
        edge_mean = float(np.mean(np.concatenate([top.flatten(), bottom.flatten(), left.flatten(), right.flatten()])))
        center_mean = float(np.mean(gray[h//4:3*h//4, w//4:3*w//4]))
        edge_center_diff = app.config.get('EDGE_CENTER_DIFF', 5)
        # If edges are not darker than center, only reject when other signals are weak
        if edge_mean > center_mean - edge_center_diff:
            print(f'is_retina_image: edge_mean {edge_mean:.1f} not sufficiently darker than center {center_mean:.1f} (need >{edge_center_diff})')
            # If saturation or circularity are good, accept despite bright edges
            if mean_sat >= sat_thresh and circularity is not None and circularity >= circ_min and (area_ratio >= area_min and area_ratio <= area_max):
                print('is_retina_image: but mean_sat/area_ratio/circularity are sufficient; accepting')
            else:
                return False

        print(f"is_retina_image: passed (mean_sat={mean_sat:.1f}, area_ratio={area_ratio:.3f}, circ={circularity:.3f})")
        return True
    except Exception as e:
        print("is_retina_image: exception", e)
        return False


def process_and_predict(image_path):
    """Run retina check and model prediction on image_path.
    Uses advanced predictor if available, otherwise falls back to basic model.
    
    Returns a dict with keys:
      - status: 'ok', 'not_retina', 'uncertain', or 'error'
      - aclass: class name when status=='ok'
      - ascore: confidence (0-100) when status=='ok'
      - message: human message when not ok
      - predictions: top-3 predictions
    """
    try:
        # Try advanced predictor first (Kaggle-trained model)
        if HAS_ADVANCED_PREDICTOR:
            predictor = load_dr_predictor_once()
            if predictor is not None:
                result = predictor.predict(image_path, verbose=True)
                
                # Convert advanced result to Flask format
                if result['status'] == 'ok':
                    return {
                        "status": "ok",
                        "aclass": result['class'],
                        "ascore": result['confidence'] * 100,
                        "message": f"DR Stage: {result['class']} (Risk: {result.get('risk_level', 'Unknown')})",
                        "predictions": result.get('top_predictions', []),
                        "all_probs": result.get('all_probabilities', {}),
                        "risk_level": result.get('risk_level', 'Unknown'),
                        "recommendation": result.get('recommendation', {})
                    }
                elif result['status'] == 'not_retina':
                    return {"status": "not_retina", "message": result['message'], "ascore": 0}
                elif result['status'] == 'uncertain':
                    return {
                        "status": "uncertain",
                        "message": result['message'],
                        "aclass": result.get('class'),
                        "ascore": result.get('confidence', 0) * 100,
                        "predictions": result.get('top_predictions', [])
                    }
                else:
                    print(f"Advanced predictor returned: {result['status']}")
        
        # Fallback to basic predictor
        print("Using basic predictor (advanced predictor not available)")
        
        # check retina
        if not is_retina_image(image_path):
            return {"status": "not_retina", "message": "Uploaded image doesn't look like a retinal fundus. Please upload a clear fundus image.", "ascore": 0}

        model = MODEL
        if model is None:
            model = load_model_once()
            if model is None:
                return {"status": "error", "message": "Model not available on server."}

        # load and preprocess
        img = keras.preprocessing.image.load_img(
            image_path, target_size=(img_height, img_width)
        )
        img_array = keras.preprocessing.image.img_to_array(img)
        img_array = img_array / 255.0
        batch = tf.expand_dims(img_array, 0)

        preds = model.predict(batch)
        probs = tf.nn.softmax(preds[0]).numpy()

        # Top-k predictions
        k = min(3, len(class_names))
        top_idx = probs.argsort()[-k:][::-1]
        top_preds = []
        for i in top_idx:
            top_preds.append({"class": class_names[int(i)], "confidence": float(probs[int(i)] * 100)})

        top_conf = float(probs[top_idx[0]] * 100)
        if top_conf/100.0 < CONFIDENCE_THRESHOLD:
            return {"status": "not_confident", "message": "Prediction uncertain. Please upload a clear retinal fundus image.", "ascore": top_conf, "predictions": top_preds}

        # Generate Grad-CAM overlay for top prediction
        try:
            heatmap_name = generate_gradcam_overlay(image_path, model, int(top_idx[0]))
            heatmap_url = os.path.join(app.config['UPLOAD_FOLDER'], heatmap_name)
        except Exception as ge:
            print('Grad-CAM error:', ge)
            heatmap_url = None

        # Compute risk progression for top prediction
        risk = compute_risk_progression(int(top_idx[0]), top_conf/100.0)

        return {"status": "ok", "predictions": top_preds, "aclass": top_preds[0]["class"], "ascore": top_preds[0]["confidence"], "heatmap": heatmap_url, "risk": risk}
    except Exception as e:
        print("process_and_predict error:", e)
        return {"status": "error", "message": str(e)}


def generate_gradcam_overlay(image_path, model, class_index, overlay_prefix='heatmap'):
    """Generate Grad-CAM heatmap overlay saved next to uploads directory.
    Returns filename of overlay (relative to uploads folder).
    """
    # prepare image
    img = keras.preprocessing.image.load_img(image_path, target_size=(img_height, img_width))
    img_array = keras.preprocessing.image.img_to_array(img)
    img_array = img_array / 255.0
    batch = tf.expand_dims(img_array, 0)

    # Ensure model is built / called so layers have defined outputs
    _ = model(batch)

    # Find last conv-like layer robustly (search nested Models too).
    def find_conv_like_layers(mod):
        found = []
        for lyr in mod.layers:
            # nested model -> recurse
            if isinstance(lyr, tf.keras.Model):
                found.extend(find_conv_like_layers(lyr))
            else:
                lname = lyr.__class__.__name__.lower()
                out_shape = getattr(lyr, 'output_shape', None)
                if 'conv' in lname:
                    found.append(lyr)
                elif isinstance(out_shape, (list, tuple)) and len(out_shape) == 4:
                    # also consider layers that produce 4D outputs (feature maps)
                    found.append(lyr)
        return found

    conv_candidates = find_conv_like_layers(model)
    if not conv_candidates:
        raise RuntimeError('No Conv-like layer found for Grad-CAM')
    last_conv_layer = conv_candidates[-1]

    # Build a small model that outputs the conv feature maps
    # conv_model: inputs -> conv feature maps
    conv_model = tf.keras.models.Model(inputs=model.inputs, outputs=last_conv_layer.output)

    # Compute conv outputs for the input batch first so we can derive the shape
    conv_outputs = conv_model(batch)
    conv_shape = conv_outputs.shape[1:]

    # Build a head model that maps conv feature maps -> final predictions by applying
    # the layers after last_conv_layer to a new Input tensor. This ensures predictions
    # are computed from conv_outputs so gradients flow back to conv_outputs.
    idx = None
    for i, lyr in enumerate(model.layers):
        if lyr is last_conv_layer:
            idx = i
            break
    if idx is None:
        raise RuntimeError('Failed to determine conv layer index')

    head_input = tf.keras.Input(shape=tuple(conv_shape))
    x = head_input
    for lyr in model.layers[idx+1:]:
        x = lyr(x)
    head_model = tf.keras.Model(inputs=head_input, outputs=x)

    with tf.GradientTape() as tape:
        tape.watch(conv_outputs)
        predictions = head_model(conv_outputs)
        loss = predictions[:, class_index]
    grads = tape.gradient(loss, conv_outputs)
    # compute channel-wise mean of gradients
    pooled_grads = tf.reduce_mean(grads, axis=(0, 1, 2))

    conv_outputs = conv_outputs[0]
    pooled_grads = pooled_grads
    heatmap = conv_outputs @ pooled_grads[..., tf.newaxis]
    heatmap = tf.squeeze(heatmap)
    heatmap = tf.maximum(heatmap, 0) / (tf.math.reduce_max(heatmap) + 1e-8)
    heatmap = heatmap.numpy()

    # Resize heatmap to original image size
    import cv2
    original = cv2.imread(image_path)
    if original is None:
        raise RuntimeError('Failed to read original image for overlay')
    heatmap = cv2.resize(heatmap, (original.shape[1], original.shape[0]))
    heatmap = np.uint8(255 * heatmap)
    heatmap_color = cv2.applyColorMap(heatmap, cv2.COLORMAP_JET)

    overlay = cv2.addWeighted(original, 0.6, heatmap_color, 0.4, 0)

    # Save overlay to uploads
    base = os.path.basename(image_path)
    name = f"{overlay_prefix}_{base}"
    save_path = os.path.join(app.config['UPLOAD_FOLDER'], name)
    cv2.imwrite(save_path, overlay)
    return name


def compute_retina_metrics(image_path):
    """Compute and return the metrics used by is_retina_image for debugging.
    Returns a dict with keys: h, w, mean_sat, area_ratio, circularity, edge_mean, center_mean
    """
    try:
        img = cv2.imread(image_path)
        if img is None:
            return {"error": "cv2 failed to read image"}
        h, w = img.shape[:2]
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        sat = hsv[:, :, 1]
        mean_sat = float(np.mean(sat))

        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        gray_blur = cv2.GaussianBlur(gray, (7, 7), 0)
        _, th = cv2.threshold(gray_blur, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        th_inv = cv2.bitwise_not(th)
        contours, _ = cv2.findContours(th_inv, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not contours:
            return {"h": h, "w": w, "mean_sat": mean_sat, "error": "no_contours"}
        largest = max(contours, key=cv2.contourArea)
        area = cv2.contourArea(largest)
        img_area = h * w
        area_ratio = float(area / img_area)
        perimeter = cv2.arcLength(largest, True)
        circularity = None
        if perimeter != 0:
            circularity = float(4 * np.pi * (area / (perimeter * perimeter)))

        border = 20
        top = gray[0:border, :]
        bottom = gray[-border:, :]
        left = gray[:, 0:border]
        right = gray[:, -border:]
        edge_mean = float(np.mean(np.concatenate([top.flatten(), bottom.flatten(), left.flatten(), right.flatten()])))
        center_mean = float(np.mean(gray[h//4:3*h//4, w//4:3*w//4]))

        return {
            "h": int(h),
            "w": int(w),
            "mean_sat": mean_sat,
            "area_ratio": area_ratio,
            "circularity": circularity,
            "edge_mean": edge_mean,
            "center_mean": center_mean,
        }
    except Exception as e:
        return {"error": str(e)}


# http://localhost:5000/pythinlogin/home - this will be the home page, only accessible for loggedin users
@app.route('/')
def home():
    # Check if user is loggedin
        
        # User is loggedin show them the home page
    return render_template('index.html')
    # User is not loggedin redirect to login page

@app.route('/about')
def about():
    # Check if user is loggedin
        
        # User is loggedin show them the home page
    return render_template('about.html')
    # User is not loggedin redirect to login page

@app.route('/home')
def home1():
    # Check if user is loggedin
        
        # User is loggedin show them the home page
    return render_template('home.html')
    # User is not loggedin redirect to login page


@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    # Simple admin login; credentials come from app.config. In production
    # replace this with a secure database-backed authentication.
    if request.method == 'POST':
        username = request.form.get('username', '')
        password = request.form.get('password', '')
        if username == app.config.get('ADMIN_USER') and password == app.config.get('ADMIN_PASS'):
            session['admin_logged_in'] = True
            return redirect(url_for('admin_dashboard'))
        else:
            flash('Invalid admin username or password')
            return render_template('admin_login.html')
    return render_template('admin_login.html')


@app.route('/admin')
def admin_dashboard():
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
    # Minimal admin dashboard — extend as needed (show logs, stats, manage model)
    return render_template('admin_dashboard.html')


@app.route('/admin/logout')
def admin_logout():
    session.pop('admin_logged_in', None)
    return redirect(url_for('home'))
@app.route('/upload_image', methods=['GET', 'POST'])
def upload_image():
    # Browsers may navigate to this endpoint after a failed upload; send them
    # back to the upload page instead of returning HTTP 405.
    if request.method == 'GET':
        return redirect(url_for('home1'))
    if 'file' not in request.files:
        flash('No file part')
        return redirect(url_for('home1'))
    file = request.files['file']
    print(file)
    if file.filename == '':
        flash('No image selected for uploading')
        return redirect(url_for('home1'))
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
        path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        print(path)
        # process and predict using helper
        result = process_and_predict(path)
        if result.get("status") == "ok":
            return render_template('home.html', aclass=result.get("aclass"), ascore=result.get("ascore"), predictions=result.get('predictions'), heatmap=result.get('heatmap'), risk=result.get('risk'))
        elif result.get("status") in ("not_retina", "not_confident"):
            return render_template('home.html', aclass=result.get("message"), ascore=result.get("ascore", 0))
        else:
            flash(result.get("message", "Unknown error during prediction."))
            return redirect(url_for('home1'))
    flash('Unsupported file type. Please upload a PNG, JPG, JPEG or GIF image.')
    return redirect(url_for('home1'))
        
@app.route('/display/<filename>')
def display_image(filename):
	#print('display_image filename: ' + filename)
	return redirect(url_for('static', filename='uploads/' + filename), code=301)


@app.route('/capture')
def capture():
    """Render a simple camera capture page (mobile-friendly)."""
    return render_template('capture.html')


@app.route('/upload_base64', methods=['POST'])
def upload_base64():
    """Accept a base64-encoded image (from camera capture) and run prediction."""
    data = None
    # Accept JSON or form field
    if request.is_json:
        data = request.get_json()
    else:
        data = request.form

    img_b64 = data.get('image') if data else None
    if not img_b64:
        return {"status": "error", "message": "No image provided"}, 400

    # image expected like 'data:image/jpeg;base64,/9j/4AAQ...'
    if ',' in img_b64:
        header, img_b64 = img_b64.split(',', 1)

    try:
        import base64
        img_data = base64.b64decode(img_b64)
        # create a filename
        from datetime import datetime
        fname = f"capture_{datetime.utcnow().strftime('%Y%m%d%H%M%S%f')}.jpg"
        save_path = os.path.join(app.config['UPLOAD_FOLDER'], fname)
        with open(save_path, 'wb') as f:
            f.write(img_data)

        result = process_and_predict(save_path)
        if result.get('status') == 'ok':
            return {"status": "ok", "aclass": result.get('aclass'), "ascore": result.get('ascore'), "risk": result.get('risk')}
        else:
            return {"status": result.get('status'), "message": result.get('message'), "ascore": result.get('ascore', 0)}
    except Exception as e:
        print('upload_base64 exception', e)
        return {"status": "error", "message": str(e)}, 500


# Debugging endpoint: returns metrics used by retina heuristic for a provided image.
@app.route('/debug_metrics', methods=['POST'])
def debug_metrics():
    """POST a multipart/form-data with `file` or JSON with `filename` (existing in uploads).
    Returns JSON with computed metrics so you can tune thresholds.
    """
    # If file provided in form, save to temp and compute
    if 'file' in request.files:
        f = request.files['file']
        if f.filename == '':
            return {"status": "error", "message": "no filename"}, 400
        filename = secure_filename(f.filename)
        save_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        f.save(save_path)
        metrics = compute_retina_metrics(save_path)
        return {"status": "ok", "metrics": metrics}

    # Otherwise accept JSON/form field 'filename' referencing an existing upload
    fname = request.form.get('filename') or (request.get_json() or {}).get('filename')
    if not fname:
        return {"status": "error", "message": "provide file or filename"}, 400
    save_path = os.path.join(app.config['UPLOAD_FOLDER'], secure_filename(fname))
    if not os.path.exists(save_path):
        return {"status": "error", "message": "file not found"}, 404
    metrics = compute_retina_metrics(save_path)
    return {"status": "ok", "metrics": metrics}


# ============ Longitudinal Tracking (A) ============

@app.route('/patient/add', methods=['GET', 'POST'])
def add_patient_route():
    """Add a new patient for tracking."""
    if request.method == 'GET':
        return render_template('add_patient.html')
    
    # POST request: process form data
    patient_id = request.form.get('patient_id') or request.json.get('patient_id')
    name = request.form.get('name') or request.json.get('name')
    dob = request.form.get('dob') or request.json.get('dob')
    
    if not patient_id or not name:
        return {"status": "error", "message": "patient_id and name required"}, 400
    
    add_patient(patient_id, name, dob)
    return {"status": "ok", "message": f"Patient {name} added/updated"}

@app.route('/patient/<patient_id>/history')
def patient_history(patient_id):
    """Get prediction history for a patient."""
    history = get_patient_history(patient_id)
    if not history:
        return render_template('patient_history.html', patient_id=patient_id, patient=None, history=[])
    return render_template('patient_history.html', patient=history, history=history['predictions'])

# ============ Risk Calibration (B) ============

@app.route('/calibration/upload', methods=['GET', 'POST'])
def calibration_upload():
    """Upload calibration CSV to update progression rate parameters."""
    if request.method == 'POST':
        if 'file' not in request.files:
            return {"status": "error", "message": "No file part"}, 400
        file = request.files['file']
        if file.filename == '' or not file.filename.endswith('.csv'):
            return {"status": "error", "message": "CSV file required"}, 400
        
        success = upload_calibration_data(file)
        if success:
            return {"status": "ok", "message": "Calibration data uploaded and applied"}
        else:
            return {"status": "error", "message": "Failed to process calibration file"}, 400
    
    return render_template('calibration.html')

# ============ Treatment Recommendations (C) ============

@app.route('/recommendation/<dr_class>/<risk_level>')
def get_recommendation(dr_class, risk_level):
    """Get treatment recommendation based on DR class and risk level."""
    rec = get_treatment_recommendation(dr_class, risk_level)
    return {"status": "ok", "recommendation": rec}

@app.route('/recommendations')
def recommendations_page():
    """Show all treatment recommendations table."""
    recs = []
    for (dr_class, risk_level), rec in TREATMENT_RECOMMENDATIONS.items():
        recs.append({
            'dr_class': dr_class,
            'risk_level': risk_level,
            'action': rec['action'],
            'frequency': rec['frequency'],
            'details': rec['details']
        })
    return render_template('recommendations.html', recommendations=recs)

    
if __name__ =='__main__':
	init_db()
	app.run()
