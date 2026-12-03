"""
Diagnostic Script for DR Model Issues
Helps identify why model is predicting same output for all images
"""

import os
import sys
import numpy as np
import cv2
import tensorflow as tf
from tensorflow.keras.models import load_model
import warnings
warnings.filterwarnings('ignore')

print("="*80)
print("DIABETIC RETINOPATHY MODEL DIAGNOSTIC")
print("="*80)

# ===================== CHECK 1: Model File =====================
print("\n[1] Checking model file...")
print("-" * 80)

model_path = 'diabetic_Retina.h5'
if os.path.exists(model_path):
    file_size = os.path.getsize(model_path) / (1024 * 1024)
    print(f"✓ Model found: {model_path}")
    print(f"  File size: {file_size:.2f} MB")
else:
    print(f"✗ Model NOT found: {model_path}")
    print(f"  Please check if file exists in: {os.getcwd()}")
    sys.exit(1)

# ===================== CHECK 2: Load Model =====================
print("\n[2] Loading model...")
print("-" * 80)

try:
    model = load_model(model_path)
    print(f"✓ Model loaded successfully!")
except Exception as e:
    print(f"✗ Error loading model: {str(e)}")
    sys.exit(1)

# ===================== CHECK 3: Model Architecture =====================
print("\n[3] Checking model architecture...")
print("-" * 80)

print(f"✓ Model summary:")
model.summary()

# Check input and output shapes
input_shape = model.input_shape
output_shape = model.output_shape

print(f"\n  Input shape: {input_shape} (expected: (None, 256, 256, 3))")
print(f"  Output shape: {output_shape} (expected: (None, 5))")

if input_shape[1:] == (256, 256, 3):
    print(f"  ✓ Input shape is correct")
else:
    print(f"  ✗ Input shape is WRONG - should be (None, 256, 256, 3)")

if output_shape[-1] == 5:
    print(f"  ✓ Output shape is correct (5 DR classes)")
else:
    print(f"  ✗ Output shape is WRONG - should be 5 classes")

# ===================== CHECK 4: TensorFlow Version =====================
print("\n[4] Checking TensorFlow version...")
print("-" * 80)

tf_version = tf.__version__
print(f"TensorFlow version: {tf_version}")
print(f"GPU available: {len(tf.config.list_physical_devices('GPU'))} GPU(s)")

# ===================== CHECK 5: Test Predictions =====================
print("\n[5] Testing model predictions...")
print("-" * 80)

CLASS_NAMES = ['Healthy', 'Mild DR', 'Moderate DR', 'Proliferate DR', 'Severe DR']

# Create synthetic test images (different patterns)
print("\nTesting with synthetic images (to check if model output varies):")

test_images = []
test_names = []

# Image 1: Bright image (like Healthy)
img1 = np.ones((256, 256, 3), dtype=np.float32) * 0.7
test_images.append(img1)
test_names.append("Bright (like Healthy)")

# Image 2: Dark with bright spots (like DR)
img2 = np.ones((256, 256, 3), dtype=np.float32) * 0.3
img2[100:150, 100:150] = 0.8
test_images.append(img2)
test_names.append("Dark with spots (like DR)")

# Image 3: Random noise
img3 = np.random.rand(256, 256, 3).astype(np.float32)
test_images.append(img3)
test_names.append("Random noise")

# Image 4: Mostly red channel
img4 = np.zeros((256, 256, 3), dtype=np.float32)
img4[:, :, 0] = 0.8  # Red channel high
test_images.append(img4)
test_names.append("Red channel (vessels)")

# Image 5: Mostly blue channel
img5 = np.zeros((256, 256, 3), dtype=np.float32)
img5[:, :, 2] = 0.8  # Blue channel high
test_images.append(img5)
test_names.append("Blue channel")

print("\nPredictions:")
predictions_vary = False
previous_pred = None

for i, (img, name) in enumerate(zip(test_images, test_names)):
    img_batch = np.expand_dims(img, axis=0)
    pred = model.predict(img_batch, verbose=0)[0]
    pred_class = np.argmax(pred)
    pred_confidence = pred[pred_class]
    
    print(f"\n{i+1}. {name}")
    print(f"   Predicted: {CLASS_NAMES[pred_class]} (confidence: {pred_confidence:.4f})")
    print(f"   All predictions: {[f'{p:.4f}' for p in pred]}")
    
    if previous_pred is not None:
        if not np.array_equal(np.argmax(previous_pred), np.argmax(pred)):
            predictions_vary = True
    
    previous_pred = pred

if predictions_vary:
    print("\n✓ GOOD: Model predictions vary for different inputs")
else:
    print("\n✗ PROBLEM: Model predicts same class for all inputs!")
    print("  This explains why you're getting same output!")
    print("  Solution: Retrain model with your DR dataset")

# ===================== CHECK 6: Check for Real DR Images =====================
print("\n[6] Checking for real DR images...")
print("-" * 80)

dr_folders = ['Healthy', 'Mild DR', 'Moderate DR', 'Proliferate DR', 'Severe DR']
found_images = {}
total_images = 0

for folder in dr_folders:
    if os.path.exists(folder):
        files = [f for f in os.listdir(folder) if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
        found_images[folder] = len(files)
        total_images += len(files)
        print(f"✓ Found {len(files)} images in {folder}/")
    else:
        found_images[folder] = 0
        print(f"✗ Folder not found: {folder}/")

if total_images == 0:
    print(f"\n✗ NO REAL DR IMAGES FOUND!")
    print(f"  This is why model predicts same output!")
    print(f"  Model was never trained on your data")
else:
    print(f"\n✓ Found {total_images} total DR images")
    print(f"  Next step: Retrain model with these images")
    print(f"  Command: python train_model_fresh.py")

# ===================== CHECK 7: Test with Real Image =====================
print("\n[7] Testing with real DR image (if available)...")
print("-" * 80)

tested = False
for folder in dr_folders:
    if os.path.exists(folder):
        files = [f for f in os.listdir(folder) if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
        if len(files) > 0:
            img_path = os.path.join(folder, files[0])
            try:
                img = cv2.imread(img_path)
                img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
                img = cv2.resize(img, (256, 256))
                img_normalized = img.astype(np.float32) / 255.0
                
                pred = model.predict(np.expand_dims(img_normalized, axis=0), verbose=0)[0]
                pred_class = np.argmax(pred)
                pred_confidence = pred[pred_class]
                
                print(f"\nTested: {os.path.basename(img_path)} from {folder}/")
                print(f"  True class: {folder}")
                print(f"  Predicted: {CLASS_NAMES[pred_class]}")
                print(f"  Confidence: {pred_confidence:.4f}")
                print(f"  All scores: {pred}")
                
                if pred_class == dr_folders.index(folder):
                    print(f"  ✓ CORRECT prediction!")
                else:
                    print(f"  ✗ WRONG prediction!")
                
                tested = True
                break
            except Exception as e:
                print(f"  Error: {str(e)}")

if not tested:
    print("  Could not test with real image (no valid images found)")

# ===================== SUMMARY =====================
print("\n" + "="*80)
print("DIAGNOSTIC SUMMARY")
print("="*80)

issues = []

if not predictions_vary:
    issues.append("Model predicts same output for all inputs")

if total_images == 0:
    issues.append("No DR training images found in dataset folders")

if len(issues) > 0:
    print("\n✗ ISSUES FOUND:")
    for i, issue in enumerate(issues, 1):
        print(f"  {i}. {issue}")
    
    print("\n🔧 SOLUTION:")
    print("  1. Organize your DR images into folders:")
    print("     - Healthy/")
    print("     - Mild DR/")
    print("     - Moderate DR/")
    print("     - Proliferate DR/")
    print("     - Severe DR/")
    print("  2. Put at least 20 images per class (50+ recommended)")
    print("  3. Run: python train_model_fresh.py")
    print("  4. Wait for training to complete")
    print("  5. Restart Flask: python main.py")
else:
    print("\n✓ No issues found!")
    print("  Model appears to be working correctly")

print("\n" + "="*80)
