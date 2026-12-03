"""
PROPERLY TRAINED CNN FOR DIABETIC RETINOPATHY CLASSIFICATION
Optimized to distinguish between similar stages (especially Moderate vs Proliferate)
"""

import os
import sys
import shutil
import numpy as np
import cv2
import matplotlib.pyplot as plt
import seaborn as sns
import warnings
warnings.filterwarnings('ignore')

print("="*80)
print("PROPER CNN TRAINING FOR DR STAGE CLASSIFICATION")
print("="*80)
print("\nThis script will properly train a CNN to distinguish all 5 DR stages")
print("Special focus: Correctly classify Moderate DR vs Proliferate DR\n")

# ===================== IMPORTS =====================
try:
    import tensorflow as tf
    from tensorflow import keras
    from tensorflow.keras import layers
    from tensorflow.keras.models import Sequential
    from tensorflow.keras.preprocessing.image import ImageDataGenerator
    from tensorflow.keras.optimizers import Adam
    from tensorflow.keras.callbacks import (
        EarlyStopping, ReduceLROnPlateau, ModelCheckpoint, 
        TensorBoard, LambdaCallback
    )
    from sklearn.model_selection import train_test_split
    from sklearn.metrics import confusion_matrix, classification_report, accuracy_score
    
    print(f"✓ TensorFlow version: {tf.__version__}")
    print(f"✓ GPU available: {len(tf.config.list_physical_devices('GPU'))} GPU(s)\n")
except ImportError as e:
    print(f"✗ Error importing libraries: {str(e)}")
    sys.exit(1)

# ===================== CONFIGURATION =====================
CLASS_NAMES = ['Healthy', 'Mild DR', 'Moderate DR', 'Proliferate DR', 'Severe DR']
IMG_SIZE = (256, 256)
BATCH_SIZE = 16  # Smaller batch for better per-sample learning
EPOCHS = 100  # More epochs for proper convergence
INITIAL_LR = 0.0005  # Lower learning rate for stability
VAL_SPLIT = 0.15
TEST_SPLIT = 0.15

# ===================== STEP 1: LOAD AND VALIDATE IMAGES =====================
print("="*80)
print("STEP 1: Loading and validating images")
print("="*80)

def load_and_validate_images():
    """Load images with validation to ensure quality"""
    X = []
    y = []
    failed_images = []
    
    for class_idx, class_name in enumerate(CLASS_NAMES):
        class_path = class_name
        
        if not os.path.exists(class_path):
            print(f"⚠️  Folder not found: {class_name}/")
            continue
        
        files = [f for f in os.listdir(class_path) if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
        
        if len(files) == 0:
            print(f"⚠️  No images in {class_name}/ folder")
            continue
        
        print(f"\nLoading {class_name} ({len(files)} images)...")
        
        loaded_count = 0
        for filename in files:
            try:
                img_path = os.path.join(class_path, filename)
                
                # Read image
                img = cv2.imread(img_path)
                if img is None:
                    failed_images.append((filename, "Cannot read - corrupted"))
                    continue
                
                # Check image validity
                if img.shape[0] < 100 or img.shape[1] < 100:
                    failed_images.append((filename, "Too small"))
                    continue
                
                # Convert to RGB
                img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
                
                # Resize
                img = cv2.resize(img, IMG_SIZE)
                
                # Normalize
                img = img.astype('float32') / 255.0
                
                X.append(img)
                y.append(class_idx)
                loaded_count += 1
                
                if loaded_count % 10 == 0:
                    print(f"  Loaded {loaded_count}/{len(files)}", end='\r')
            
            except Exception as e:
                failed_images.append((filename, str(e)))
                continue
        
        print(f"  ✓ Successfully loaded {loaded_count}/{len(files)} images")
        
        if len(files) - loaded_count > 0:
            print(f"  ⚠️  Skipped {len(files) - loaded_count} corrupted images")
    
    if len(failed_images) > 0 and len(failed_images) <= 5:
        print(f"\nFailed images:")
        for fname, reason in failed_images:
            print(f"  - {fname}: {reason}")
    
    return np.array(X), np.array(y)

X, y = load_and_validate_images()

if len(X) == 0:
    print("\n❌ ERROR: No images loaded!")
    sys.exit(1)

print(f"\n✓ Total images loaded: {len(X)}")
print(f"  Shape: {X.shape}")

# Count per class
for class_idx, class_name in enumerate(CLASS_NAMES):
    count = np.sum(y == class_idx)
    if count > 0:
        print(f"  {class_name}: {count} images")
    else:
        print(f"  {class_name}: 0 images (⚠️  No training data!)")

# ===================== STEP 2: SHUFFLE AND SPLIT =====================
print("\n" + "="*80)
print("STEP 2: Shuffling and splitting data")
print("="*80)

# Shuffle
indices = np.arange(len(X))
np.random.seed(42)
np.random.shuffle(indices)
X = X[indices]
y = y[indices]

# Split
X_temp, X_test, y_temp, y_test = train_test_split(
    X, y, test_size=TEST_SPLIT, random_state=42, stratify=y
)

X_train, X_val, y_train, y_val = train_test_split(
    X_temp, y_temp, test_size=VAL_SPLIT/(1-TEST_SPLIT), random_state=42, stratify=y_temp
)

print(f"✓ Training set: {len(X_train)} images")
print(f"✓ Validation set: {len(X_val)} images")
print(f"✓ Test set: {len(X_test)} images")

# ===================== STEP 3: BUILD OPTIMIZED CNN =====================
print("\n" + "="*80)
print("STEP 3: Building optimized CNN model")
print("="*80)

def build_optimized_cnn(input_shape=(256, 256, 3), num_classes=5):
    """Build CNN optimized for DR stage classification"""
    
    model = Sequential([
        # ===== BLOCK 1: Initial feature extraction =====
        layers.Conv2D(32, (3, 3), activation='relu', padding='same', input_shape=input_shape),
        layers.BatchNormalization(),
        layers.Conv2D(32, (3, 3), activation='relu', padding='same'),
        layers.BatchNormalization(),
        layers.Conv2D(32, (3, 3), activation='relu', padding='same'),
        layers.BatchNormalization(),
        layers.MaxPooling2D((2, 2)),
        layers.Dropout(0.25),
        
        # ===== BLOCK 2: Intermediate features =====
        layers.Conv2D(64, (3, 3), activation='relu', padding='same'),
        layers.BatchNormalization(),
        layers.Conv2D(64, (3, 3), activation='relu', padding='same'),
        layers.BatchNormalization(),
        layers.Conv2D(64, (3, 3), activation='relu', padding='same'),
        layers.BatchNormalization(),
        layers.MaxPooling2D((2, 2)),
        layers.Dropout(0.25),
        
        # ===== BLOCK 3: Higher level features =====
        layers.Conv2D(128, (3, 3), activation='relu', padding='same'),
        layers.BatchNormalization(),
        layers.Conv2D(128, (3, 3), activation='relu', padding='same'),
        layers.BatchNormalization(),
        layers.Conv2D(128, (3, 3), activation='relu', padding='same'),
        layers.BatchNormalization(),
        layers.MaxPooling2D((2, 2)),
        layers.Dropout(0.3),
        
        # ===== BLOCK 4: Deep features =====
        layers.Conv2D(256, (3, 3), activation='relu', padding='same'),
        layers.BatchNormalization(),
        layers.Conv2D(256, (3, 3), activation='relu', padding='same'),
        layers.BatchNormalization(),
        layers.Conv2D(256, (3, 3), activation='relu', padding='same'),
        layers.BatchNormalization(),
        layers.MaxPooling2D((2, 2)),
        layers.Dropout(0.3),
        
        # ===== BLOCK 5: Deep feature refinement =====
        layers.Conv2D(512, (3, 3), activation='relu', padding='same'),
        layers.BatchNormalization(),
        layers.Conv2D(512, (3, 3), activation='relu', padding='same'),
        layers.BatchNormalization(),
        layers.MaxPooling2D((2, 2)),
        layers.Dropout(0.4),
        
        # ===== GLOBAL POOLING =====
        layers.GlobalAveragePooling2D(),
        
        # ===== DENSE LAYERS FOR CLASSIFICATION =====
        layers.Dense(1024, activation='relu'),
        layers.BatchNormalization(),
        layers.Dropout(0.5),
        
        layers.Dense(512, activation='relu'),
        layers.BatchNormalization(),
        layers.Dropout(0.5),
        
        layers.Dense(256, activation='relu'),
        layers.BatchNormalization(),
        layers.Dropout(0.4),
        
        layers.Dense(128, activation='relu'),
        layers.BatchNormalization(),
        layers.Dropout(0.3),
        
        # ===== OUTPUT LAYER =====
        layers.Dense(num_classes, activation='softmax')
    ])
    
    return model

model = build_optimized_cnn(input_shape=(256, 256, 3), num_classes=len(CLASS_NAMES))

print("✓ Model created with optimized architecture")
print(f"  Total parameters: {model.count_params():,}")

# ===================== STEP 4: COMPILE MODEL =====================
print("\n" + "="*80)
print("STEP 4: Compiling model")
print("="*80)

optimizer = Adam(learning_rate=INITIAL_LR)
model.compile(
    optimizer=optimizer,
    loss='sparse_categorical_crossentropy',
    metrics=['accuracy']
)

print("✓ Model compiled")
print(f"  Optimizer: Adam (lr={INITIAL_LR})")
print(f"  Loss: sparse_categorical_crossentropy")
print(f"  Metrics: accuracy")

# ===================== STEP 5: ADVANCED DATA AUGMENTATION =====================
print("\n" + "="*80)
print("STEP 5: Setting up advanced data augmentation")
print("="*80)

# Aggressive augmentation for better generalization
train_datagen = ImageDataGenerator(
    rotation_range=20,
    width_shift_range=0.15,
    height_shift_range=0.15,
    horizontal_flip=True,
    zoom_range=0.25,
    brightness_range=[0.75, 1.25],
    shear_range=0.15,
    fill_mode='reflect'
)

print("✓ Data augmentation configured:")
print("  - Rotation: ±20°")
print("  - Shift: ±15%")
print("  - Zoom: 0.75x to 1.25x")
print("  - Brightness: 0.75 to 1.25")
print("  - Shear: ±15°")
print("  - Horizontal flip: Yes")

# ===================== STEP 6: CALLBACKS =====================
print("\n" + "="*80)
print("STEP 6: Setting up training callbacks")
print("="*80)

# Early stopping
early_stop = EarlyStopping(
    monitor='val_accuracy',
    patience=15,
    restore_best_weights=True,
    verbose=1,
    min_delta=0.001
)

# Learning rate reduction
reduce_lr = ReduceLROnPlateau(
    monitor='val_loss',
    factor=0.5,
    patience=5,
    min_lr=1e-8,
    verbose=1
)

# Model checkpoint
checkpoint = ModelCheckpoint(
    'diabetic_Retina_best.h5',
    monitor='val_accuracy',
    save_best_only=True,
    verbose=0
)

# Custom callback to show per-class accuracy
def show_per_class_accuracy(epoch, logs):
    if epoch % 10 == 0 and epoch > 0:
        y_pred = np.argmax(model.predict(X_val, verbose=0), axis=1)
        val_accuracy = accuracy_score(y_val, y_pred)
        print(f"  Epoch {epoch}: Val Accuracy (per-sample): {val_accuracy:.4f}")

per_class_cb = LambdaCallback(on_epoch_end=show_per_class_accuracy)

print("✓ Callbacks configured")

# ===================== STEP 7: TRAIN MODEL =====================
print("\n" + "="*80)
print("STEP 7: Training model (be patient - this takes time!)")
print("="*80)
print(f"\nTraining configuration:")
print(f"  Batch size: {BATCH_SIZE}")
print(f"  Epochs: {EPOCHS}")
print(f"  Initial learning rate: {INITIAL_LR}")
print(f"  Data augmentation: ON (aggressive)")
print(f"  Early stopping: YES (patience=15)")
print(f"\nStarting training...\n")

history = model.fit(
    train_datagen.flow(X_train, y_train, batch_size=BATCH_SIZE),
    steps_per_epoch=len(X_train) // BATCH_SIZE,
    validation_data=(X_val, y_val),
    epochs=EPOCHS,
    callbacks=[early_stop, reduce_lr, checkpoint, per_class_cb],
    verbose=1
)

print("\n✓ Training completed!")

# ===================== STEP 8: EVALUATE ON TEST SET =====================
print("\n" + "="*80)
print("STEP 8: Evaluating model on test set")
print("="*80)

test_loss, test_accuracy = model.evaluate(X_test, y_test, verbose=0)
print(f"\n✓ Test Set Performance:")
print(f"  Loss: {test_loss:.4f}")
print(f"  Accuracy: {test_accuracy:.4f} ({test_accuracy*100:.2f}%)")

# Get predictions
y_pred_test = np.argmax(model.predict(X_test, verbose=0), axis=1)

# Confusion matrix
cm = confusion_matrix(y_test, y_pred_test)
print(f"\nConfusion Matrix:")
print(cm)

# Per-class metrics
print(f"\n✓ Per-class Performance:")
report = classification_report(y_test, y_pred_test, target_names=CLASS_NAMES, digits=4)
print(report)

# ===================== STEP 9: DETAILED ANALYSIS =====================
print("\n" + "="*80)
print("STEP 9: Detailed analysis (especially Moderate vs Proliferate)")
print("="*80)

# Check if Proliferate is being confused with Moderate
moderate_idx = 2  # Moderate DR
proliferate_idx = 3  # Proliferate DR

# Find Proliferate images in test set
proliferate_test_mask = y_test == proliferate_idx
if np.any(proliferate_test_mask):
    proliferate_predictions = y_pred_test[proliferate_test_mask]
    
    correct_count = np.sum(proliferate_predictions == proliferate_idx)
    confused_with_moderate = np.sum(proliferate_predictions == moderate_idx)
    
    print(f"\nProliferate DR Analysis:")
    print(f"  Total Proliferate images in test set: {np.sum(proliferate_test_mask)}")
    print(f"  Correctly classified: {correct_count}")
    print(f"  Confused with Moderate: {confused_with_moderate}")
    print(f"  Accuracy: {correct_count/np.sum(proliferate_test_mask)*100:.1f}%")
    
    if confused_with_moderate > correct_count:
        print(f"\n  ⚠️  WARNING: Proliferate images are being classified as Moderate!")
        print(f"  This suggests the model needs more Proliferate training images")
        print(f"  Recommendation: Ensure you have 50+ high-quality Proliferate images")

# Check Moderate vs Proliferate confusion
moderate_test_mask = y_test == moderate_idx
if np.any(moderate_test_mask):
    print(f"\nModerate DR Analysis:")
    moderate_predictions = y_pred_test[moderate_test_mask]
    correct_moderate = np.sum(moderate_predictions == moderate_idx)
    confused_with_proliferate = np.sum(moderate_predictions == proliferate_idx)
    
    print(f"  Total Moderate images in test set: {np.sum(moderate_test_mask)}")
    print(f"  Correctly classified: {correct_moderate}")
    print(f"  Confused with Proliferate: {confused_with_proliferate}")
    print(f"  Accuracy: {correct_moderate/np.sum(moderate_test_mask)*100:.1f}%")

# ===================== STEP 10: SAVE MODEL =====================
print("\n" + "="*80)
print("STEP 10: Saving trained model")
print("="*80)

model.save('diabetic_Retina_properly_trained.h5')
print("✓ Saved: diabetic_Retina_properly_trained.h5")

# Replace main model
shutil.copy('diabetic_Retina_properly_trained.h5', 'diabetic_Retina.h5')
print("✓ Copied to: diabetic_Retina.h5 (active model)")

# ===================== STEP 11: VISUALIZATIONS =====================
print("\n" + "="*80)
print("STEP 11: Creating visualizations")
print("="*80)

# Training history
fig, axes = plt.subplots(1, 2, figsize=(15, 5))

axes[0].plot(history.history['accuracy'], label='Train', linewidth=2)
axes[0].plot(history.history['val_accuracy'], label='Validation', linewidth=2)
axes[0].set_title('Model Accuracy', fontsize=14, fontweight='bold')
axes[0].set_xlabel('Epoch')
axes[0].set_ylabel('Accuracy')
axes[0].legend()
axes[0].grid(True, alpha=0.3)

axes[1].plot(history.history['loss'], label='Train', linewidth=2)
axes[1].plot(history.history['val_loss'], label='Validation', linewidth=2)
axes[1].set_title('Model Loss', fontsize=14, fontweight='bold')
axes[1].set_xlabel('Epoch')
axes[1].set_ylabel('Loss')
axes[1].legend()
axes[1].grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig('training_history.png', dpi=150, bbox_inches='tight')
print("✓ Saved: training_history.png")
plt.close()

# Confusion matrix heatmap
plt.figure(figsize=(10, 8))
sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', 
            xticklabels=CLASS_NAMES, yticklabels=CLASS_NAMES,
            cbar_kws={'label': 'Count'})
plt.title('Confusion Matrix - Test Set', fontsize=14, fontweight='bold')
plt.ylabel('True Label')
plt.xlabel('Predicted Label')
plt.tight_layout()
plt.savefig('confusion_matrix.png', dpi=150, bbox_inches='tight')
print("✓ Saved: confusion_matrix.png")
plt.close()

# ===================== STEP 12: FINAL SUMMARY =====================
print("\n" + "="*80)
print("✅ TRAINING COMPLETE!")
print("="*80)

print(f"\n📊 Final Results:")
print(f"  Test Accuracy: {test_accuracy*100:.2f}%")
print(f"  Best Model: diabetic_Retina.h5")

if test_accuracy > 0.85:
    print(f"  Status: ✅ EXCELLENT (>85% accuracy)")
elif test_accuracy > 0.75:
    print(f"  Status: ✅ GOOD (>75% accuracy)")
elif test_accuracy > 0.65:
    print(f"  Status: ⚠️  FAIR (>65% accuracy) - May need more training data")
else:
    print(f"  Status: ❌ POOR (<65% accuracy) - Check training data quality")

print(f"\n📈 Training Summary:")
print(f"  Total epochs trained: {len(history.history['loss'])}")
print(f"  Final training accuracy: {history.history['accuracy'][-1]:.4f}")
print(f"  Final validation accuracy: {history.history['val_accuracy'][-1]:.4f}")

print(f"\n📁 Files saved:")
print(f"  - diabetic_Retina.h5 (main model - READY FOR DEPLOYMENT)")
print(f"  - diabetic_Retina_properly_trained.h5 (backup)")
print(f"  - diabetic_Retina_best.h5 (best checkpoint during training)")
print(f"  - training_history.png (accuracy/loss curves)")
print(f"  - confusion_matrix.png (per-class performance)")

print(f"\n🚀 Next Steps:")
print(f"  1. Restart Flask server:")
print(f"     taskkill /IM python.exe /F")
print(f"     python main.py")
print(f"  2. Test in browser: http://127.0.0.1:5000")
print(f"  3. Upload different DR stage images")
print(f"  4. Verify Proliferate is NOT classified as Moderate anymore!")

print(f"\n" + "="*80)
