"""
DR Stage Classification Tester
Tests each DR stage individually and verifies model predictions are correct.
"""

import os
import numpy as np
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras.preprocessing.image import load_img, img_to_array
import cv2
import matplotlib.pyplot as plt

MODEL_PATH = 'diabetic_Retina.h5'
IMG_SIZE = (256, 256)
CLASS_NAMES = ['Healthy', 'Mild DR', 'Moderate DR', 'Proliferate DR', 'Severe DR']

print("=" * 70)
print("DR STAGE CLASSIFICATION TESTER")
print("=" * 70)

# Load model
print("\n1. Loading model...")
try:
    model = keras.models.load_model(MODEL_PATH)
    print(f"   ✓ Model loaded: {MODEL_PATH}")
except Exception as e:
    print(f"   ✗ Error loading model: {e}")
    exit()

# Ask for test folder
print("\n2. Enter the path to your DR test images folder:")
print("   (Should contain: Healthy/, Mild DR/, Moderate DR/, etc.)")
test_dir = input("\n   Path: ").strip('"')

if not os.path.exists(test_dir):
    print(f"   ✗ Path not found: {test_dir}")
    exit()

# Test each class
print("\n3. Testing each DR stage...\n")

results = {}

for class_idx, class_name in enumerate(CLASS_NAMES):
    class_path = os.path.join(test_dir, class_name)
    
    print(f"\n{'='*70}")
    print(f"CLASS {class_idx + 1}: {class_name}")
    print(f"{'='*70}")
    
    if not os.path.exists(class_path):
        print(f"   ⚠️  Folder not found: {class_path}")
        continue
    
    # Get images
    image_files = [f for f in os.listdir(class_path) 
                  if f.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp'))]
    
    if not image_files:
        print(f"   ⚠️  No images found in {class_path}")
        continue
    
    print(f"   Found {len(image_files)} images")
    
    correct = 0
    total = min(5, len(image_files))  # Test up to 5 images per class
    predictions_summary = {cn: 0 for cn in CLASS_NAMES}
    
    for i, img_file in enumerate(image_files[:total]):
        img_path = os.path.join(class_path, img_file)
        
        try:
            # Load and preprocess
            img = load_img(img_path, target_size=IMG_SIZE)
            img_array = img_to_array(img) / 255.0
            batch = np.expand_dims(img_array, 0)
            
            # Predict
            preds = model.predict(batch, verbose=0)
            probs = tf.nn.softmax(preds[0]).numpy()
            pred_class_idx = np.argmax(probs)
            pred_class = CLASS_NAMES[pred_class_idx]
            confidence = probs[pred_class_idx] * 100
            
            # Track
            predictions_summary[pred_class] += 1
            
            # Check if correct
            is_correct = (pred_class_idx == class_idx)
            if is_correct:
                correct += 1
                status = "✓"
            else:
                status = "✗"
            
            print(f"\n   Image {i+1}/{total}: {img_file}")
            print(f"   {status} Predicted: {pred_class} ({confidence:.1f}%)")
            print(f"      True: {class_name}")
            
            # Show top 3 predictions
            top_3_idx = np.argsort(probs)[-3:][::-1]
            print(f"      Top predictions:")
            for rank, idx in enumerate(top_3_idx, 1):
                print(f"        {rank}. {CLASS_NAMES[idx]}: {probs[idx]*100:.1f}%")
            
        except Exception as e:
            print(f"   ✗ Error processing {img_file}: {e}")
    
    # Summary for this class
    accuracy = (correct / total * 100) if total > 0 else 0
    results[class_name] = {
        'accuracy': accuracy,
        'correct': correct,
        'total': total,
        'predictions': predictions_summary
    }
    
    print(f"\n   Class {class_name} Accuracy: {accuracy:.1f}% ({correct}/{total})")
    print(f"   Predicted as:")
    for pred_class, count in predictions_summary.items():
        if count > 0:
            print(f"     - {pred_class}: {count} times")

# Final summary
print(f"\n\n{'='*70}")
print("FINAL TEST SUMMARY")
print(f"{'='*70}\n")

print("Per-Class Accuracy:")
for class_name in CLASS_NAMES:
    if class_name in results:
        acc = results[class_name]['accuracy']
        print(f"  {class_name:20s}: {acc:5.1f}% ({results[class_name]['correct']}/{results[class_name]['total']})")
    else:
        print(f"  {class_name:20s}: NOT TESTED")

# Overall assessment
overall_correct = sum(r['correct'] for r in results.values())
overall_total = sum(r['total'] for r in results.values())
overall_acc = (overall_correct / overall_total * 100) if overall_total > 0 else 0

print(f"\nOverall Accuracy: {overall_acc:.1f}% ({overall_correct}/{overall_total})")

# Recommendations
print(f"\n{'='*70}")
print("RECOMMENDATIONS")
print(f"{'='*70}\n")

if overall_acc >= 85:
    print("✓ EXCELLENT: Model is working well!")
    print("  - All DR stages are being identified correctly")
    print("  - Ready for deployment in production")
elif overall_acc >= 70:
    print("⚠ GOOD BUT NEEDS IMPROVEMENT")
    print("  - Model identifies most stages correctly")
    print("  - Consider retraining with more data")
    print("  - Focus on classes with <70% accuracy")
elif overall_acc >= 50:
    print("⚠ NEEDS IMPROVEMENT")
    print("  - Model still confusing some DR stages")
    print("  - Recommended: Retrain using train_model.ipynb")
    print("  - Check data quality and balance")
else:
    print("✗ NOT WORKING PROPERLY")
    print("  - Model is making random predictions")
    print("  - REQUIRED: Complete retraining with proper dataset")
    print("  - See: train_model.ipynb and MODEL_RETRAINING_GUIDE.md")

print(f"\n{'='*70}\n")
