"""
Fresh CNN Model Training for Diabetic Retinopathy Stage Classification
This script trains a CNN model from scratch on DR images with proper validation
"""

import os
import numpy as np
import cv2
import matplotlib.pyplot as plt
from sklearn.model_selection import train_test_split
from sklearn.metrics import confusion_matrix, classification_report, accuracy_score
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers
from tensorflow.keras.models import Sequential
from tensorflow.keras.preprocessing.image import ImageDataGenerator
from tensorflow.keras.optimizers import Adam
from tensorflow.keras.callbacks import EarlyStopping, ReduceLROnPlateau, ModelCheckpoint
import warnings
warnings.filterwarnings('ignore')

print(f"TensorFlow Version: {tf.__version__}")
print(f"GPU Available: {tf.config.list_physical_devices('GPU')}")

# ===================== CONFIGURATION =====================
DATA_DIR = input("Enter path to DR dataset folder (or press Enter for current directory): ").strip() or "."
CLASS_NAMES = ['Healthy', 'Mild DR', 'Moderate DR', 'Proliferate DR', 'Severe DR']
IMG_SIZE = (256, 256)
BATCH_SIZE = 32
EPOCHS = 50
LEARNING_RATE = 0.001
VAL_SPLIT = 0.2
TEST_SPLIT = 0.1

# ===================== STEP 1: LOAD IMAGES =====================
print("\n" + "="*60)
print("STEP 1: Loading images from dataset")
print("="*60)

def load_images_from_folder(folder_path, class_idx):
    """Load images from a class folder"""
    images = []
    labels = []
    
    if not os.path.exists(folder_path):
        print(f"⚠️  Folder not found: {folder_path}")
        return images, labels
    
    valid_extensions = ('.jpg', '.jpeg', '.png', '.JPG', '.JPEG', '.PNG')
    files = [f for f in os.listdir(folder_path) if f.lower().endswith(valid_extensions)]
    
    print(f"\nLoading {len(files)} images from {os.path.basename(folder_path)}...")
    
    for i, filename in enumerate(files):
        try:
            img_path = os.path.join(folder_path, filename)
            img = cv2.imread(img_path)
            
            if img is None:
                continue
            
            # Convert BGR to RGB
            img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            
            # Resize to standard size
            img = cv2.resize(img, IMG_SIZE)
            
            # Normalize to [0, 1]
            img = img.astype('float32') / 255.0
            
            images.append(img)
            labels.append(class_idx)
            
            if (i + 1) % 10 == 0:
                print(f"  Loaded {i + 1}/{len(files)} images...", end='\r')
        
        except Exception as e:
            print(f"  ⚠️  Error loading {filename}: {str(e)}")
            continue
    
    print(f"  ✓ Successfully loaded {len(images)} images")
    return np.array(images), np.array(labels)

# Load all classes
X = []
y = []

for class_idx, class_name in enumerate(CLASS_NAMES):
    class_path = os.path.join(DATA_DIR, class_name)
    imgs, lbls = load_images_from_folder(class_path, class_idx)
    
    if len(imgs) > 0:
        X.append(imgs)
        y.append(lbls)
    else:
        print(f"⚠️  No images found for class: {class_name}")

if len(X) == 0:
    print("\n❌ ERROR: No images found in any class folder!")
    print(f"Please organize your data as:")
    print(f"  {DATA_DIR}/")
    print(f"  ├── Healthy/")
    print(f"  ├── Mild DR/")
    print(f"  ├── Moderate DR/")
    print(f"  ├── Proliferate DR/")
    print(f"  └── Severe DR/")
    exit(1)

# Concatenate all data
X = np.concatenate(X, axis=0)
y = np.concatenate(y, axis=0)

print(f"\n✓ Dataset Summary:")
print(f"  Total images: {len(X)}")
print(f"  Image shape: {X.shape}")
print(f"  Classes: {np.unique(y)}")
for class_idx, class_name in enumerate(CLASS_NAMES):
    count = np.sum(y == class_idx)
    if count > 0:
        print(f"    {class_name}: {count} images")

# Shuffle data
indices = np.arange(len(X))
np.random.shuffle(indices)
X = X[indices]
y = y[indices]

# ===================== STEP 2: SPLIT DATA =====================
print("\n" + "="*60)
print("STEP 2: Splitting data into train/val/test")
print("="*60)

# First split: 80% train+val, 20% test
X_temp, X_test, y_temp, y_test = train_test_split(
    X, y, test_size=TEST_SPLIT, random_state=42, stratify=y
)

# Second split: 80% train, 20% val (of the temp data)
X_train, X_val, y_train, y_val = train_test_split(
    X_temp, y_temp, test_size=VAL_SPLIT, random_state=42, stratify=y_temp
)

print(f"✓ Data split completed:")
print(f"  Training set: {len(X_train)} images")
print(f"  Validation set: {len(X_val)} images")
print(f"  Test set: {len(X_test)} images")

# ===================== STEP 3: BUILD CNN MODEL =====================
print("\n" + "="*60)
print("STEP 3: Building CNN model")
print("="*60)

def build_cnn_model(input_shape=(256, 256, 3), num_classes=5):
    """Build a custom CNN model for DR classification"""
    model = Sequential([
        # Block 1
        layers.Conv2D(32, (3, 3), activation='relu', padding='same', input_shape=input_shape),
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
        
        # Global Average Pooling
        layers.GlobalAveragePooling2D(),
        
        # Dense layers
        layers.Dense(512, activation='relu'),
        layers.BatchNormalization(),
        layers.Dropout(0.5),
        
        layers.Dense(256, activation='relu'),
        layers.BatchNormalization(),
        layers.Dropout(0.5),
        
        # Output layer
        layers.Dense(num_classes, activation='softmax')
    ])
    
    return model

model = build_cnn_model(input_shape=(256, 256, 3), num_classes=len(CLASS_NAMES))

# Compile model
optimizer = Adam(learning_rate=LEARNING_RATE)
model.compile(
    optimizer=optimizer,
    loss='sparse_categorical_crossentropy',
    metrics=['accuracy']
)

print("✓ Model created successfully!")
print(f"\nModel Architecture:")
model.summary()

# ===================== STEP 4: DATA AUGMENTATION =====================
print("\n" + "="*60)
print("STEP 4: Setting up data augmentation")
print("="*60)

# Create augmentation for training data
train_augmentation = ImageDataGenerator(
    rotation_range=15,
    width_shift_range=0.1,
    height_shift_range=0.1,
    horizontal_flip=True,
    zoom_range=0.2,
    brightness_range=[0.8, 1.2],
    fill_mode='nearest'
)

print("✓ Data augmentation configured")

# ===================== STEP 5: TRAIN MODEL =====================
print("\n" + "="*60)
print("STEP 5: Training model")
print("="*60)

# Callbacks
early_stop = EarlyStopping(
    monitor='val_loss',
    patience=10,
    restore_best_weights=True,
    verbose=1
)

reduce_lr = ReduceLROnPlateau(
    monitor='val_loss',
    factor=0.5,
    patience=5,
    min_lr=1e-7,
    verbose=1
)

checkpoint = ModelCheckpoint(
    'diabetic_Retina_best.h5',
    monitor='val_accuracy',
    save_best_only=True,
    verbose=1
)

# Train with augmentation
print(f"\nTraining with:")
print(f"  Batch size: {BATCH_SIZE}")
print(f"  Epochs: {EPOCHS}")
print(f"  Learning rate: {LEARNING_RATE}")

history = model.fit(
    train_augmentation.flow(X_train, y_train, batch_size=BATCH_SIZE),
    steps_per_epoch=len(X_train) // BATCH_SIZE,
    validation_data=(X_val, y_val),
    epochs=EPOCHS,
    callbacks=[early_stop, reduce_lr, checkpoint],
    verbose=1
)

print("\n✓ Training completed!")

# ===================== STEP 6: EVALUATE MODEL =====================
print("\n" + "="*60)
print("STEP 6: Evaluating model")
print("="*60)

# Evaluate on test set
test_loss, test_accuracy = model.evaluate(X_test, y_test, verbose=0)
print(f"\n✓ Test Set Performance:")
print(f"  Loss: {test_loss:.4f}")
print(f"  Accuracy: {test_accuracy:.4f} ({test_accuracy*100:.2f}%)")

# Get predictions
y_pred = np.argmax(model.predict(X_test, verbose=0), axis=1)

# Confusion matrix
cm = confusion_matrix(y_test, y_pred)
print(f"\nConfusion Matrix:")
print(cm)

# Classification report
print(f"\nPer-class Performance:")
print(classification_report(y_test, y_pred, target_names=CLASS_NAMES))

# ===================== STEP 7: SAVE MODEL =====================
print("\n" + "="*60)
print("STEP 7: Saving trained model")
print("="*60)

model.save('diabetic_Retina_retrained.h5')
print("✓ Model saved as: diabetic_Retina_retrained.h5")

# Also save as the main model
import shutil
shutil.copy('diabetic_Retina_retrained.h5', 'diabetic_Retina.h5')
print("✓ Also copied to: diabetic_Retina.h5 (active model)")

# ===================== STEP 8: VISUALIZE RESULTS =====================
print("\n" + "="*60)
print("STEP 8: Generating visualizations")
print("="*60)

# Plot training history
fig, axes = plt.subplots(1, 2, figsize=(15, 5))

# Accuracy
axes[0].plot(history.history['accuracy'], label='Train Accuracy')
axes[0].plot(history.history['val_accuracy'], label='Val Accuracy')
axes[0].set_title('Model Accuracy')
axes[0].set_xlabel('Epoch')
axes[0].set_ylabel('Accuracy')
axes[0].legend()
axes[0].grid(True)

# Loss
axes[1].plot(history.history['loss'], label='Train Loss')
axes[1].plot(history.history['val_loss'], label='Val Loss')
axes[1].set_title('Model Loss')
axes[1].set_xlabel('Epoch')
axes[1].set_ylabel('Loss')
axes[1].legend()
axes[1].grid(True)

plt.tight_layout()
plt.savefig('training_history.png', dpi=150, bbox_inches='tight')
print("✓ Training history saved as: training_history.png")

# Confusion matrix heatmap
import seaborn as sns
plt.figure(figsize=(10, 8))
sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', 
            xticklabels=CLASS_NAMES, yticklabels=CLASS_NAMES)
plt.title('Confusion Matrix - Test Set')
plt.ylabel('True Label')
plt.xlabel('Predicted Label')
plt.tight_layout()
plt.savefig('confusion_matrix.png', dpi=150, bbox_inches='tight')
print("✓ Confusion matrix saved as: confusion_matrix.png")

# ===================== STEP 9: TEST WITH SAMPLES =====================
print("\n" + "="*60)
print("STEP 9: Testing with sample predictions")
print("="*60)

# Test on first image from each class
print("\nSample Predictions (first image from each class):")
print("-" * 80)

for class_idx, class_name in enumerate(CLASS_NAMES):
    class_path = os.path.join(DATA_DIR, class_name)
    files = [f for f in os.listdir(class_path) if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
    
    if len(files) > 0:
        img_path = os.path.join(class_path, files[0])
        img = cv2.imread(img_path)
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        img = cv2.resize(img, IMG_SIZE)
        img_normalized = img.astype('float32') / 255.0
        
        # Predict
        pred_probs = model.predict(np.expand_dims(img_normalized, axis=0), verbose=0)[0]
        pred_class_idx = np.argmax(pred_probs)
        pred_class_name = CLASS_NAMES[pred_class_idx]
        pred_confidence = pred_probs[pred_class_idx]
        
        status = "✓" if pred_class_idx == class_idx else "✗"
        print(f"{status} True: {class_name:15} → Predicted: {pred_class_name:15} (Confidence: {pred_confidence:.4f})")

print("\n" + "="*60)
print("TRAINING COMPLETE!")
print("="*60)
print("\n✓ Model ready for deployment")
print("✓ Next step: Restart Flask server to use new model")
print("  Command: python main.py")
print("\n✓ Training results saved:")
print("  - Model: diabetic_Retina.h5")
print("  - History: training_history.png")
print("  - Confusion Matrix: confusion_matrix.png")
