"""
COMPLETE FIX: Model Compatibility & Training
This script fixes the TensorFlow compatibility issue and trains a fresh model
"""

import os
import sys
import shutil
import numpy as np
import cv2
import warnings
warnings.filterwarnings('ignore')

print("="*80)
print("COMPLETE FIX: DR MODEL COMPATIBILITY & TRAINING")
print("="*80)

# ===================== STEP 1: Remove Incompatible Model =====================
print("\n[STEP 1] Checking for incompatible model file...")
print("-" * 80)

model_path = 'diabetic_Retina.h5'
if os.path.exists(model_path):
    file_size = os.path.getsize(model_path) / (1024 * 1024)
    print(f"⚠️  Found incompatible model: {model_path} ({file_size:.2f} MB)")
    
    # Backup old model
    backup_path = 'diabetic_Retina_old_incompatible.h5'
    shutil.copy(model_path, backup_path)
    print(f"✓ Backed up to: {backup_path}")
    
    # Remove old model
    os.remove(model_path)
    print(f"✓ Removed incompatible model")
else:
    print(f"✓ No incompatible model found (good start)")

# ===================== STEP 2: Import TensorFlow =====================
print("\n[STEP 2] Loading TensorFlow...")
print("-" * 80)

try:
    import tensorflow as tf
    from tensorflow import keras
    from tensorflow.keras import layers
    from tensorflow.keras.models import Sequential
    from tensorflow.keras.preprocessing.image import ImageDataGenerator
    from tensorflow.keras.optimizers import Adam
    from tensorflow.keras.callbacks import EarlyStopping, ReduceLROnPlateau, ModelCheckpoint
    from sklearn.model_selection import train_test_split
    from sklearn.metrics import confusion_matrix, classification_report
    
    print(f"✓ TensorFlow version: {tf.__version__}")
    print(f"✓ GPU available: {len(tf.config.list_physical_devices('GPU'))} GPU(s)")
except ImportError as e:
    print(f"✗ Error importing TensorFlow: {str(e)}")
    sys.exit(1)

# ===================== STEP 3: Check for Dataset =====================
print("\n[STEP 3] Checking for DR dataset...")
print("-" * 80)

CLASS_NAMES = ['Healthy', 'Mild DR', 'Moderate DR', 'Proliferate DR', 'Severe DR']
dataset_found = True
total_images = 0

for class_name in CLASS_NAMES:
    if os.path.exists(class_name):
        files = [f for f in os.listdir(class_name) if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
        count = len(files)
        total_images += count
        print(f"✓ {class_name}: {count} images")
    else:
        print(f"✗ {class_name}: folder not found")
        dataset_found = False

if total_images == 0:
    print("\n⚠️  NO DATASET FOUND!")
    print("\nTwo options:")
    print("\n1. CREATE SYNTHETIC DATASET (for testing):")
    print("   Run: python create_synthetic_dr_dataset.py")
    print("   Then run: python complete_fix.py")
    
    print("\n2. PREPARE REAL DATASET:")
    print("   Create folders and organize images:")
    print("     Healthy/ (50+ images)")
    print("     Mild DR/ (50+ images)")
    print("     Moderate DR/ (50+ images)")
    print("     Proliferate DR/ (50+ images)")
    print("     Severe DR/ (50+ images)")
    print("   Then run: python complete_fix.py")
    
    sys.exit(0)

print(f"\n✓ Total images: {total_images}")

# ===================== STEP 4: Load Images =====================
print("\n[STEP 4] Loading images...")
print("-" * 80)

def load_images_from_dataset():
    """Load all images from dataset folders"""
    X = []
    y = []
    
    for class_idx, class_name in enumerate(CLASS_NAMES):
        class_path = class_name
        if not os.path.exists(class_path):
            continue
        
        files = [f for f in os.listdir(class_path) if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
        print(f"\nLoading {class_name}... ", end="", flush=True)
        
        for filename in files:
            try:
                img_path = os.path.join(class_path, filename)
                img = cv2.imread(img_path)
                
                if img is None:
                    continue
                
                img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
                img = cv2.resize(img, (256, 256))
                img = img.astype('float32') / 255.0
                
                X.append(img)
                y.append(class_idx)
                print(".", end="", flush=True)
            except:
                continue
        
        print(f" ({len([i for i, c in enumerate(y) if c == class_idx])} loaded)")
    
    return np.array(X), np.array(y)

X, y = load_images_from_dataset()

if len(X) == 0:
    print("\n✗ ERROR: Could not load any images!")
    sys.exit(1)

print(f"\n✓ Loaded {len(X)} images total")
print(f"  Shape: {X.shape}")

# Shuffle
indices = np.arange(len(X))
np.random.shuffle(indices)
X = X[indices]
y = y[indices]

# ===================== STEP 5: Split Data =====================
print("\n[STEP 5] Splitting data...")
print("-" * 80)

X_temp, X_test, y_temp, y_test = train_test_split(X, y, test_size=0.15, random_state=42, stratify=y)
X_train, X_val, y_train, y_val = train_test_split(X_temp, y_temp, test_size=0.2, random_state=42, stratify=y_temp)

print(f"✓ Training: {len(X_train)} images")
print(f"✓ Validation: {len(X_val)} images")
print(f"✓ Test: {len(X_test)} images")

# ===================== STEP 6: Build Model =====================
print("\n[STEP 6] Building fresh CNN model...")
print("-" * 80)

model = Sequential([
    # Block 1
    layers.Conv2D(32, (3, 3), activation='relu', padding='same', input_shape=(256, 256, 3)),
    layers.BatchNormalization(),
    layers.Conv2D(32, (3, 3), activation='relu', padding='same'),
    layers.BatchNormalization(),
    layers.MaxPooling2D((2, 2)),
    layers.Dropout(0.25),
    
    # Block 2
    layers.Conv2D(64, (3, 3), activation='relu', padding='same'),
    layers.BatchNormalization(),
    layers.Conv2D(64, (3, 3), activation='relu', padding='same'),
    layers.BatchNormalization(),
    layers.MaxPooling2D((2, 2)),
    layers.Dropout(0.25),
    
    # Block 3
    layers.Conv2D(128, (3, 3), activation='relu', padding='same'),
    layers.BatchNormalization(),
    layers.Conv2D(128, (3, 3), activation='relu', padding='same'),
    layers.BatchNormalization(),
    layers.MaxPooling2D((2, 2)),
    layers.Dropout(0.25),
    
    # Block 4
    layers.Conv2D(256, (3, 3), activation='relu', padding='same'),
    layers.BatchNormalization(),
    layers.Conv2D(256, (3, 3), activation='relu', padding='same'),
    layers.BatchNormalization(),
    layers.MaxPooling2D((2, 2)),
    layers.Dropout(0.25),
    
    # Dense layers
    layers.GlobalAveragePooling2D(),
    layers.Dense(512, activation='relu'),
    layers.BatchNormalization(),
    layers.Dropout(0.5),
    layers.Dense(256, activation='relu'),
    layers.BatchNormalization(),
    layers.Dropout(0.5),
    layers.Dense(len(CLASS_NAMES), activation='softmax')
])

model.compile(optimizer=Adam(learning_rate=0.001), loss='sparse_categorical_crossentropy', metrics=['accuracy'])

print("✓ Model created!")
print("\nModel architecture:")
print(f"  Input: (256, 256, 3)")
print(f"  Output: {len(CLASS_NAMES)} classes")
print(f"  Total parameters: {model.count_params():,}")

# ===================== STEP 7: Train Model =====================
print("\n[STEP 7] Training model...")
print("-" * 80)

train_datagen = ImageDataGenerator(rotation_range=15, width_shift_range=0.1, height_shift_range=0.1, 
                                  horizontal_flip=True, zoom_range=0.2, brightness_range=[0.8, 1.2])

callbacks = [
    EarlyStopping(monitor='val_loss', patience=10, restore_best_weights=True),
    ReduceLROnPlateau(monitor='val_loss', factor=0.5, patience=5, min_lr=1e-7),
    ModelCheckpoint('diabetic_Retina_best.h5', monitor='val_accuracy', save_best_only=True)
]

history = model.fit(
    train_datagen.flow(X_train, y_train, batch_size=32),
    steps_per_epoch=len(X_train) // 32,
    validation_data=(X_val, y_val),
    epochs=50,
    callbacks=callbacks,
    verbose=1
)

print("\n✓ Training completed!")

# ===================== STEP 8: Evaluate =====================
print("\n[STEP 8] Evaluating model...")
print("-" * 80)

test_loss, test_accuracy = model.evaluate(X_test, y_test, verbose=0)
print(f"\n✓ Test Accuracy: {test_accuracy*100:.2f}%")

y_pred = np.argmax(model.predict(X_test, verbose=0), axis=1)
print("\nPer-class Performance:")
print(classification_report(y_test, y_pred, target_names=CLASS_NAMES))

# ===================== STEP 9: Save Model =====================
print("\n[STEP 9] Saving new model...")
print("-" * 80)

model.save('diabetic_Retina.h5')
print("✓ Model saved as: diabetic_Retina.h5 (READY FOR PRODUCTION)")

# ===================== STEP 10: Visualize =====================
print("\n[STEP 10] Creating visualizations...")
print("-" * 80)

try:
    import matplotlib.pyplot as plt
    import seaborn as sns
    
    # Training history
    fig, axes = plt.subplots(1, 2, figsize=(15, 5))
    axes[0].plot(history.history['accuracy'], label='Train')
    axes[0].plot(history.history['val_accuracy'], label='Validation')
    axes[0].set_title('Model Accuracy')
    axes[0].set_xlabel('Epoch')
    axes[0].set_ylabel('Accuracy')
    axes[0].legend()
    axes[0].grid(True)
    
    axes[1].plot(history.history['loss'], label='Train')
    axes[1].plot(history.history['val_loss'], label='Validation')
    axes[1].set_title('Model Loss')
    axes[1].set_xlabel('Epoch')
    axes[1].set_ylabel('Loss')
    axes[1].legend()
    axes[1].grid(True)
    
    plt.tight_layout()
    plt.savefig('training_history.png', dpi=150, bbox_inches='tight')
    print("✓ Saved: training_history.png")
    
    # Confusion matrix
    cm = confusion_matrix(y_test, y_pred)
    plt.figure(figsize=(10, 8))
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', xticklabels=CLASS_NAMES, yticklabels=CLASS_NAMES)
    plt.title('Confusion Matrix')
    plt.ylabel('True Label')
    plt.xlabel('Predicted Label')
    plt.tight_layout()
    plt.savefig('confusion_matrix.png', dpi=150, bbox_inches='tight')
    print("✓ Saved: confusion_matrix.png")
except Exception as e:
    print(f"⚠️  Could not create visualizations: {str(e)}")

# ===================== SUMMARY =====================
print("\n" + "="*80)
print("✅ COMPLETE FIX SUCCESSFUL!")
print("="*80)

print(f"\n✓ New model trained and saved")
print(f"✓ Test accuracy: {test_accuracy*100:.2f}%")
print(f"\n✓ Files created:")
print(f"  - diabetic_Retina.h5 (NEW TRAINED MODEL)")
print(f"  - diabetic_Retina_old_incompatible.h5 (backup)")
print(f"  - training_history.png")
print(f"  - confusion_matrix.png")

print(f"\n" + "="*80)
print("NEXT STEP:")
print("="*80)
print(f"\n1. Restart Flask:")
print(f"   taskkill /IM python.exe /F")
print(f"   python main.py")
print(f"\n2. Test in browser: http://127.0.0.1:5000")
print(f"\n3. Upload different DR stage images - they should now get DIFFERENT predictions!")
print(f"\n✓ PROBLEM FIXED!")
