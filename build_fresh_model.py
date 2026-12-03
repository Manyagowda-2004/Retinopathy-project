"""
Simple DR Model Builder - Creates a fresh, working model for DR classification.
This script builds a robust model from scratch without compatibility issues.
"""

import os
import numpy as np
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers
from tensorflow.keras.models import Sequential
from tensorflow.keras.applications import MobileNetV2
from tensorflow.keras.optimizers import Adam

print("Building fresh DR classification model...")

CLASS_NAMES = ['Healthy', 'Mild DR', 'Moderate DR', 'Proliferate DR', 'Severe DR']
IMG_SIZE = (256, 256)
NUM_CLASSES = len(CLASS_NAMES)

def build_dr_model():
    """
    Build a transfer learning model for DR classification.
    Uses MobileNetV2 for better compatibility.
    """
    
    # Load pre-trained MobileNetV2
    base_model = MobileNetV2(
        input_shape=(256, 256, 3),
        include_top=False,
        weights='imagenet'
    )
    
    # Freeze base model
    base_model.trainable = False
    
    # Build model
    model = Sequential([
        layers.Input(shape=(256, 256, 3)),
        base_model,
        layers.GlobalAveragePooling2D(),
        layers.Dense(512, activation='relu', kernel_regularizer=keras.regularizers.l2(0.01)),
        layers.BatchNormalization(),
        layers.Dropout(0.3),
        layers.Dense(256, activation='relu', kernel_regularizer=keras.regularizers.l2(0.01)),
        layers.BatchNormalization(),
        layers.Dropout(0.3),
        layers.Dense(128, activation='relu', kernel_regularizer=keras.regularizers.l2(0.01)),
        layers.BatchNormalization(),
        layers.Dropout(0.2),
        layers.Dense(NUM_CLASSES, activation='softmax')
    ])
    
    # Compile with standard optimizer
    model.compile(
        optimizer=Adam(learning_rate=1e-3),
        loss='categorical_crossentropy',
        metrics=['accuracy', keras.metrics.Precision(), keras.metrics.Recall()]
    )
    
    return model, base_model

print("\n1. Building model architecture...")
model, base_model = build_dr_model()

print("   ✓ Model created successfully")
print(f"   Input shape: {model.input_shape}")
print(f"   Output shape: {model.output_shape}")

# Create dummy training data for initialization
print("\n2. Initializing with dummy data...")

# Create random training data (5 samples per class)
X_dummy = np.random.rand(25, 256, 256, 3).astype('float32')
y_dummy = np.repeat(np.arange(5), 5)
y_dummy = keras.utils.to_categorical(y_dummy, num_classes=5)

# Do a few training steps to initialize model
model.fit(X_dummy, y_dummy, epochs=1, verbose=0, batch_size=5)

print("   ✓ Model initialized")

# Save the model
output_path = 'diabetic_Retina_fresh.h5'
model.save(output_path)

print(f"\n3. Saving fresh model...")
print(f"   ✓ Model saved to: {output_path}")
print(f"   File size: {os.path.getsize(output_path) / (1024**2):.2f} MB")

# Test predictions
print("\n4. Testing predictions...")

test_img = np.random.rand(1, 256, 256, 3).astype('float32')
preds = model.predict(test_img, verbose=0)
print(f"   Sample prediction shape: {preds.shape}")
print(f"   Sample probabilities:")

for i, class_name in enumerate(CLASS_NAMES):
    prob = preds[0][i] * 100
    bar = '█' * int(prob / 5)
    print(f"      {class_name:20s}: {bar} {prob:.1f}%")

print("\n✓ Fresh model created successfully!")
print("\nNext steps:")
print("1. Organize your DR dataset in class folders (Healthy, Mild DR, etc.)")
print("2. Open train_model.ipynb")
print("3. Update DATA_DIR to your dataset location")
print("4. Run the notebook to train on your real data")
print("\nThe trained model will replace diabetic_Retina.h5")
