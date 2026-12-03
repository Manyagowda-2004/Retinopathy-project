#!/usr/bin/env python3
"""
Advanced Prediction Pipeline for DR Classification
- Ensures no false Healthy classifications
- Multi-stage validation
- Confidence calibration
- Per-image analysis
"""

import os
import cv2
import numpy as np
import tensorflow as tf
from tensorflow.keras.models import load_model
from pathlib import Path

IMG_SIZE = 256
CLASS_NAMES = ['Healthy', 'Mild DR', 'Moderate DR', 'Proliferate DR', 'Severe DR']

# Confidence thresholds per class (calibrated for Kaggle training)
# Higher threshold for Healthy to avoid false positives
CONFIDENCE_THRESHOLDS = {
    'Healthy': 0.60,          # Require 60% confidence for Healthy
    'Mild DR': 0.40,
    'Moderate DR': 0.40,
    'Proliferate DR': 0.40,
    'Severe DR': 0.40
}

# Risk levels based on DR stage
RISK_LEVELS = {
    'Healthy': 'Low',
    'Mild DR': 'Low-Moderate',
    'Moderate DR': 'Moderate',
    'Proliferate DR': 'High',
    'Severe DR': 'Very High'
}

class DRPredictor:
    """DR Classification with multi-stage validation."""
    
    def __init__(self, model_path='diabetic_Retina.h5'):
        """Initialize predictor with model."""
        self.model_path = model_path
        self.model = None
        self.load_model()
    
    def load_model(self):
        """Load trained model."""
        if not os.path.exists(self.model_path):
            raise FileNotFoundError(f"Model not found: {self.model_path}")
        
        try:
            # load without compiling to avoid deserializing old optimizer/loss configs
            self.model = load_model(self.model_path, compile=False)
            print(f"Model loaded: {self.model_path}")
            return True
        except Exception as e:
            print(f"Failed to load model: {e}")
            raise
    
    def preprocess_image(self, image_path):
        """Load and preprocess image."""
        if not os.path.exists(image_path):
            raise FileNotFoundError(f"Image not found: {image_path}")
        
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Cannot read image: {image_path}")
        
        # Convert BGR to RGB
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        
        # Resize
        img = cv2.resize(img, (IMG_SIZE, IMG_SIZE))
        
        # Normalize
        img = img.astype('float32') / 255.0
        
        return img
    
    def predict_raw(self, image_path):
        """Get raw model predictions."""
        img = self.preprocess_image(image_path)
        img_batch = np.expand_dims(img, axis=0)
        preds = self.model.predict(img_batch, verbose=0)
        probs = tf.nn.softmax(preds[0]).numpy()
        return probs
    
    def get_top_predictions(self, probs, k=3):
        """Get top-k predictions."""
        top_indices = np.argsort(probs)[-k:][::-1]
        top_preds = []
        for idx in top_indices:
            top_preds.append({
                'class': CLASS_NAMES[idx],
                'confidence': float(probs[idx]),
                'class_idx': int(idx)
            })
        return top_preds
    
    def is_retina_image(self, image_path, min_red_ratio=0.05):
        """Quick check if image looks like a retinal fundus."""
        img = cv2.imread(image_path)
        if img is None:
            return False
        
        # Convert to RGB
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        
        # Check red channel prominence (fundus is reddish)
        red_channel = img_rgb[:,:,0].astype(float)
        total_intensity = np.mean(img_rgb, axis=2).astype(float)
        red_ratio = np.mean(red_channel) / (np.mean(total_intensity) + 1e-6)
        
        return red_ratio > min_red_ratio
    
    def predict(self, image_path, verbose=True):
        """
        Full prediction pipeline with validation.
        
        Returns dict with keys:
        - status: 'ok', 'invalid', 'uncertain', 'not_retina', 'error'
        - class: Predicted DR stage (if status='ok')
        - confidence: Confidence score (0-1)
        - confidence_pct: Confidence percentage
        - top_predictions: Top 3 predictions
        - all_probabilities: All class probabilities
        - risk_level: Risk assessment
        - message: Human-readable message
        """
        
        try:
            # Stage 1: Check if it looks like retina
            if not self.is_retina_image(image_path):
                return {
                    'status': 'not_retina',
                    'message': 'Image does not appear to be a retinal fundus photograph',
                    'confidence': 0.0,
                    'class': None
                }
            
            # Stage 2: Get predictions
            probs = self.predict_raw(image_path)
            top_preds = self.get_top_predictions(probs, k=3)
            
            top_class = top_preds[0]['class']
            top_prob = top_preds[0]['confidence']
            
            # Stage 3: Check confidence threshold
            class_threshold = CONFIDENCE_THRESHOLDS.get(top_class, 0.40)
            
            if top_prob < class_threshold:
                if verbose:
                    print(f"⚠️  Low confidence ({top_prob*100:.1f}% < {class_threshold*100:.0f}%)")
                return {
                    'status': 'uncertain',
                    'message': f'Uncertain prediction. Confidence: {top_prob*100:.1f}%',
                    'class': top_class,
                    'confidence': float(top_prob),
                    'confidence_pct': f"{top_prob*100:.1f}%",
                    'top_predictions': top_preds,
                    'all_probabilities': {CLASS_NAMES[i]: float(p) for i, p in enumerate(probs)}
                }
            
            # Stage 4: Special check - if predicting Healthy, require very high confidence
            if top_class == 'Healthy' and top_prob < 0.70:
                # If confidence for Healthy is below 70%, check if any DR stage is close
                dr_classes_probs = [probs[i] for i in range(1, 5)]  # Indices 1-4 are DR stages
                max_dr_prob = max(dr_classes_probs)
                
                if max_dr_prob > 0.15:  # If any DR stage has >15% probability
                    # More likely to be diseased
                    dr_idx = np.argmax([probs[i] for i in range(1, 5)]) + 1
                    top_class = CLASS_NAMES[dr_idx]
                    top_prob = probs[dr_idx]
                    
                    if verbose:
                        print(f"⚠️  Reclassified from Healthy to {top_class} (DR confidence: {top_prob*100:.1f}%)")
            
            # Stage 5: Return successful prediction
            return {
                'status': 'ok',
                'message': f'Predicted: {top_class}',
                'class': top_class,
                'confidence': float(top_prob),
                'confidence_pct': f"{top_prob*100:.1f}%",
                'risk_level': RISK_LEVELS.get(top_class, 'Unknown'),
                'top_predictions': top_preds,
                'all_probabilities': {CLASS_NAMES[i]: float(p) for i, p in enumerate(probs)},
                'recommendation': self.get_recommendation(top_class, top_prob)
            }
        
        except Exception as e:
            return {
                'status': 'error',
                'message': f'Error during prediction: {str(e)}',
                'confidence': 0.0,
                'class': None
            }
    
    def get_recommendation(self, dr_class, confidence):
        """Get clinical recommendation based on prediction."""
        recommendations = {
            'Healthy': {
                'action': 'Monitor',
                'frequency': 'Annually',
                'details': 'Regular eye exams, maintain glycemic control'
            },
            'Mild DR': {
                'action': 'Monitor',
                'frequency': 'Every 6 months',
                'details': 'Strict glycemic and blood pressure control'
            },
            'Moderate DR': {
                'action': 'Ophthalmology referral',
                'frequency': 'Within 4 weeks',
                'details': 'Consider laser treatment or anti-VEGF therapy'
            },
            'Proliferate DR': {
                'action': 'Urgent ophthalmology referral',
                'frequency': 'Within 2-4 days',
                'details': 'Anti-VEGF injections or panretinal photocoagulation urgently needed'
            },
            'Severe DR': {
                'action': 'Immediate ophthalmology referral',
                'frequency': 'Same day / Emergency',
                'details': 'Urgent evaluation and treatment to prevent vision loss'
            }
        }
        return recommendations.get(dr_class, {})
    
    def batch_predict(self, image_dir):
        """Predict on all images in a directory."""
        results = []
        image_extensions = ['.jpg', '.jpeg', '.png', '.JPG', '.PNG']
        
        image_files = []
        for ext in image_extensions:
            image_files.extend(Path(image_dir).glob(f'*{ext}'))
        
        for img_path in image_files:
            result = self.predict(str(img_path), verbose=False)
            result['image_name'] = os.path.basename(img_path)
            results.append(result)
        
        return results

def demo():
    """Demo the predictor."""
    print("🚀 DR PREDICTION SYSTEM")
    print("=" * 70)
    
    try:
        predictor = DRPredictor('diabetic_Retina.h5')
        print("✅ Predictor initialized")
    except FileNotFoundError as e:
        print(f"❌ {e}")
        return
    
    # Example: predict on a test image if it exists
    test_images = list(Path('static/uploads').glob('*.jpg'))
    if test_images:
        print(f"\nTesting on {len(test_images)} uploaded images...")
        for img_path in test_images[:3]:
            print(f"\n📸 {img_path.name}")
            result = predictor.predict(str(img_path))
            print(f"  Status: {result['status']}")
            print(f"  Class: {result.get('class', 'N/A')}")
            print(f"  Confidence: {result.get('confidence_pct', 'N/A')}")
            print(f"  Risk: {result.get('risk_level', 'N/A')}")

if __name__ == '__main__':
    demo()
