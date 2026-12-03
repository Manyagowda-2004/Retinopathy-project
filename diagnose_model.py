"""
Quick diagnostic script to test if your current model can differentiate between DR stages.
Run this to identify the exact problem with your model.
"""

import os
import numpy as np
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras.preprocessing.image import load_img, img_to_array
import matplotlib.pyplot as plt

# Configuration
MODEL_PATH = 'diabetic_Retina.h5'
IMG_SIZE = (256, 256)
CLASS_NAMES = ['Healthy', 'Mild DR', 'Moderate DR', 'Proliferate DR', 'Severe DR']

def diagnose_model():
    """Diagnose if model is working properly."""
    
    print("=" * 60)
    print("DIABETIC RETINOPATHY MODEL DIAGNOSTIC")
    print("=" * 60)
    
    # Check if model exists
    if not os.path.exists(MODEL_PATH):
        print(f"\n❌ ERROR: Model file not found: {MODEL_PATH}")
        print(f"   Current directory: {os.getcwd()}")
        print(f"   Files in directory:")
        for f in os.listdir('.'):
            if f.endswith('.h5'):
                print(f"     - {f}")
        return
    
    print(f"\n✓ Model found: {MODEL_PATH}")
    
    # Load model
    try:
        model = keras.models.load_model(MODEL_PATH)
        print(f"✓ Model loaded successfully")
        print(f"  Input shape: {model.input_shape}")
        print(f"  Output shape: {model.output_shape}")
    except Exception as e:
        print(f"❌ Error loading model: {e}")
        return
    
    # Check output layer
    print(f"\n--- Model Architecture ---")
    print(f"Total layers: {len(model.layers)}")
    
    try:
        output_shape = model.layers[-1].output_shape
        print(f"Output layer shape: {output_shape}")
        
        if output_shape[-1] != len(CLASS_NAMES):
            print(f"❌ WARNING: Output size {output_shape[-1]} != Number of classes {len(CLASS_NAMES)}")
    except:
        pass
    
    # Test with synthetic images
    print(f"\n--- Testing with Synthetic Images ---")
    print(f"Creating dummy images to test model consistency...")
    
    # Create 5 different random "images"
    dummy_images = []
    for i in range(5):
        # Create random image
        img = np.random.rand(256, 256, 3).astype('float32')
        dummy_images.append(img)
    
    # Make predictions
    print(f"\nPredictions on random images:")
    predictions_list = []
    
    for i, img in enumerate(dummy_images):
        batch = np.expand_dims(img, 0)
        preds = model.predict(batch, verbose=0)
        probs = tf.nn.softmax(preds[0]).numpy()
        
        top_class_idx = np.argmax(probs)
        top_confidence = probs[top_class_idx]
        
        predictions_list.append(probs)
        
        print(f"\n  Image {i+1}:")
        print(f"    Predicted: {CLASS_NAMES[top_class_idx]} ({top_confidence*100:.1f}%)")
        
        # Show all probabilities
        for class_idx, class_name in enumerate(CLASS_NAMES):
            bar_length = int(probs[class_idx] * 20)
            bar = '█' * bar_length
            print(f"      {class_name:20s}: {bar} {probs[class_idx]*100:.2f}%")
    
    # Analyze predictions
    print(f"\n--- Prediction Analysis ---")
    predictions_array = np.array(predictions_list)
    
    # Check if all predictions are identical
    all_same = np.allclose(predictions_array[0], predictions_array[1:])
    
    if all_same:
        print(f"❌ PROBLEM DETECTED: Model makes IDENTICAL predictions for different inputs!")
        print(f"   This indicates model collapse or constant output.")
        print(f"   \n   Possible causes:")
        print(f"   1. Model was not trained properly")
        print(f"   2. Model weights are corrupted")
        print(f"   3. Output layer is broken")
        print(f"\n   ACTION: Retrain the model using train_model.ipynb")
    else:
        print(f"✓ Model produces different predictions for different inputs")
        
        # Check for variation
        std_per_class = np.std(predictions_array, axis=0)
        avg_std = np.mean(std_per_class)
        
        print(f"\n  Average variation across predictions: {avg_std:.4f}")
        if avg_std < 0.05:
            print(f"  ⚠️  WARNING: Low variation - predictions may be too similar")
        else:
            print(f"  ✓ Predictions show good variation")
    
    # Check probability distribution
    print(f"\n--- Probability Distribution Analysis ---")
    mean_prob_per_class = np.mean(predictions_array, axis=0)
    
    print(f"Average probability per class:")
    for class_idx, class_name in enumerate(CLASS_NAMES):
        prob = mean_prob_per_class[class_idx]
        print(f"  {class_name:20s}: {prob:.4f}")
    
    max_prob = np.max(mean_prob_per_class)
    min_prob = np.min(mean_prob_per_class)
    
    if max_prob > 0.8:
        print(f"\n❌ WARNING: Model heavily biased toward {CLASS_NAMES[np.argmax(mean_prob_per_class)]}")
        print(f"   (Probability: {max_prob*100:.1f}%)")
    else:
        print(f"\n✓ Probabilities are reasonably distributed")
    
    # Overall diagnosis
    print(f"\n--- OVERALL DIAGNOSIS ---")
    
    if all_same:
        print(f"❌ CRITICAL: Model is not functioning properly")
        print(f"\n   SOLUTION:")
        print(f"   1. Open: MODEL_RETRAINING_GUIDE.md")
        print(f"   2. Follow the step-by-step retraining instructions")
        print(f"   3. Use train_model.ipynb with your DR dataset")
    else:
        print(f"✓ Model appears to be functioning")
        print(f"\n   Next step: Test with real retinal fundus images")
        print(f"   If predictions are still wrong, check dataset quality")
    
    print("\n" + "=" * 60)

if __name__ == '__main__':
    diagnose_model()
