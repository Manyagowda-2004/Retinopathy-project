#!/usr/bin/env python3
"""
Test predictions on Kaggle images to ensure:
- No healthy classification for diseased images
- Accurate predictions for all DR stages
"""

import os
import cv2
import numpy as np
import tensorflow as tf
from tensorflow.keras.models import load_model
import matplotlib.pyplot as plt
from pathlib import Path
import random

# Configuration
MODEL_PATH = 'diabetic_Retina.h5'
KAGGLE_DATA_DIR = 'diabetic_retinopathy_kaggle_data'  # Directory where Kaggle data is organized
IMG_SIZE = 256
CONFIDENCE_THRESHOLD = 0.40

# DR classes
CLASS_NAMES = ['Healthy', 'Mild DR', 'Moderate DR', 'Proliferate DR', 'Severe DR']
CLASS_FOLDERS = {
    'Healthy': 0,
    'Mild DR': 1,
    'Moderate DR': 2,
    'Proliferate DR': 3,
    'Severe DR': 4
}

def preprocess_image(image_path):
    """Load and preprocess image for model prediction."""
    img = cv2.imread(image_path)
    if img is None:
        #!/usr/bin/env python3
        """
        Test predictions on Kaggle images to ensure:
        - No healthy classification for diseased images
        - Accurate predictions for all DR stages
        """

        import os
        import cv2
        import numpy as np
        import tensorflow as tf
        from tensorflow.keras.models import load_model
        from pathlib import Path
        import random

        # Configuration
        MODEL_PATH = 'diabetic_Retina.h5'
        KAGGLE_DATA_DIR = 'diabetic_retinopathy_kaggle_data'  # Directory where Kaggle data is organized
        IMG_SIZE = 256
        CONFIDENCE_THRESHOLD = 0.40

        # DR classes
        CLASS_NAMES = ['Healthy', 'Mild DR', 'Moderate DR', 'Proliferate DR', 'Severe DR']
        CLASS_FOLDERS = {
            'Healthy': 0,
            'Mild DR': 1,
            'Moderate DR': 2,
            'Proliferate DR': 3,
            'Severe DR': 4
        }


        def preprocess_image(image_path):
            """Load and preprocess image for model prediction."""
            img = cv2.imread(image_path)
            if img is None:
                print(f"Could not load image: {image_path}")
                return None

            # Resize to model input size
            img = cv2.resize(img, (IMG_SIZE, IMG_SIZE))

            # Convert BGR to RGB
            img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)

            # Normalize to [0, 1]
            img = img.astype('float32') / 255.0

            return img


        def predict_image(model, image_path):
            """Make prediction on single image."""
            img = preprocess_image(image_path)
            if img is None:
                return None

            # Add batch dimension
            img_batch = np.expand_dims(img, axis=0)

            # Get predictions
            preds = model.predict(img_batch, verbose=0)
            probs = tf.nn.softmax(preds[0]).numpy()

            # Get top prediction
            top_idx = np.argmax(probs)
            top_prob = probs[top_idx]

            return {
                'class': CLASS_NAMES[top_idx],
                'confidence': float(top_prob),
                'all_probs': probs,
                'top_idx': int(top_idx)
            }


        def test_single_image(model, image_path, true_class=None):
            """Test single image and show results."""
            result = predict_image(model, image_path)
            if result is None:
                return

            predicted = result['class']
            confidence = result['confidence'] * 100

            print(f"\nImage: {os.path.basename(image_path)}")
            if true_class:
                print(f"   True Class: {true_class}")
            print(f"   Predicted: {predicted}")
            print(f"   Confidence: {confidence:.2f}%")
            print(f"   All probabilities:")
            for i, (cls, prob) in enumerate(zip(CLASS_NAMES, result['all_probs'])):
                bar = "#" * int(prob * 30)
                print(f"      {cls:15} {prob*100:6.2f}% {bar}")

            # Check if prediction is correct
            if true_class:
                if predicted == true_class:
                    print("   CORRECT")
                else:
                    print(f"   WRONG (Expected {true_class})")

            return result


        def test_all_classes(model):
            """Test random images from each class."""
            print("=" * 70)
            print("TESTING PREDICTIONS ON KAGGLE DATASET")
            print("=" * 70)

            results_by_class = {cls: [] for cls in CLASS_NAMES}

            # Test 3 images from each class
            for class_name, class_idx in CLASS_FOLDERS.items():
                class_dir = os.path.join(KAGGLE_DATA_DIR, class_name)

                if not os.path.exists(class_dir):
                    print(f"\nDirectory not found: {class_dir}")
                    print(f"   Make sure you've downloaded Kaggle dataset with: python train_from_kaggle.py")
                    continue

                # Get all images in this class
                images = []
                for ext in ['*.jpg', '*.png', '*.JPG', '*.PNG']:
                    images.extend(Path(class_dir).glob(ext))

                if not images:
                    print(f"\nNo images found in: {class_dir}")
                    continue

                print(f"\n{'=' * 70}")
                print(f"Testing: {class_name} ({len(images)} images available)")
                print(f"{'=' * 70}")

                # Test up to 3 random images
                test_images = random.sample(images, min(3, len(images)))

                for img_path in test_images:
                    result = test_single_image(model, str(img_path), true_class=class_name)
                    if result:
                        results_by_class[class_name].append(result)

            return results_by_class


        def print_summary(results_by_class):
            """Print summary of accuracy per class."""
            print("\n" + "=" * 70)
            print("SUMMARY")
            print("=" * 70)

            total_correct = 0
            total_predictions = 0

            for class_name in CLASS_NAMES:
                predictions = results_by_class[class_name]
                if not predictions:
                    continue

                correct = sum(1 for p in predictions if p['class'] == class_name)
                total = len(predictions)
                accuracy = (correct / total * 100) if total > 0 else 0

                print(f"\n{class_name}:")
                print(f"  Accuracy: {accuracy:.1f}% ({correct}/{total})")
                print(f"  Avg Confidence: {np.mean([p['confidence'] for p in predictions])*100:.1f}%")

                total_correct += correct
                total_predictions += total

            overall_accuracy = (total_correct / total_predictions * 100) if total_predictions > 0 else 0
            print(f"\n{'─' * 70}")
            print(f"Overall Accuracy: {overall_accuracy:.1f}% ({total_correct}/{total_predictions})")

            # Check for Healthy misclassifications
            print("\n" + "─" * 70)
            print("CRITICAL CHECK: Healthy vs Diseased")
            print("─" * 70)

            diseased_classes = ['Mild DR', 'Moderate DR', 'Proliferate DR', 'Severe DR']
            diseased_predicted_as_healthy = 0
            diseased_total = 0

            for class_name in diseased_classes:
                predictions = results_by_class[class_name]
                for p in predictions:
                    diseased_total += 1
                    if p['class'] == 'Healthy':
                        diseased_predicted_as_healthy += 1

            if diseased_total > 0:
                healthy_error_rate = (diseased_predicted_as_healthy / diseased_total * 100)
                print(f"Diseased images predicted as HEALTHY: {diseased_predicted_as_healthy}/{diseased_total}")
                print(f"Error Rate: {healthy_error_rate:.1f}%")

                if diseased_predicted_as_healthy == 0:
                    print("PASS: No diseased images predicted as Healthy!")
                else:
                    print("FAIL: Some diseased images are being predicted as Healthy")
            else:
                print("Not enough diseased samples to evaluate")


        def test_specific_image(model, image_path):
            """Test a specific image file."""
            print("\n" + "=" * 70)
            print(f"TESTING SPECIFIC IMAGE")
            print("=" * 70)
            print(f"Path: {image_path}")

            if not os.path.exists(image_path):
                print(f"File not found: {image_path}")
                return

            result = test_single_image(model, image_path)

            if result:
                print("\n" + "─" * 70)
                print("All Predictions:")
                for i, (cls, prob) in enumerate(zip(CLASS_NAMES, result['all_probs'])):
                    bar = "#" * int(prob * 40)
                    print(f"  {i+1}. {cls:15} {prob*100:6.2f}% {bar}")


        def main():
            print("KAGGLE PREDICTION TEST")
            print("=" * 70)

            # Check if model exists
            if not os.path.exists(MODEL_PATH):
                print(f"Model not found: {MODEL_PATH}")
                print("\nSteps to fix:")
                print("1. Run: python train_from_kaggle.py")
                print("2. Wait for training to complete")
                print("3. Then run this script")
                return

            print(f"\nLoading model: {MODEL_PATH}")
            try:
                model = load_model(MODEL_PATH)
                print(f"Model loaded successfully!")
                print(f"   Model input shape: {model.input_shape}")
                print(f"   Model output shape: {model.output_shape}")
            except Exception as e:
                print(f"Failed to load model: {e}")
                return

            # Check if Kaggle data exists
            if not os.path.exists(KAGGLE_DATA_DIR):
                print(f"\nKaggle data directory not found: {KAGGLE_DATA_DIR}")
                print("\nSteps to fix:")
                print("1. Run: python train_from_kaggle.py")
                print("2. This will download and organize Kaggle dataset")
                print("3. Then run this script again")
                return

            print(f"\nKaggle data directory found: {KAGGLE_DATA_DIR}")

            # Test all classes
            results = test_all_classes(model)

            # Print summary
            print_summary(results)

            # Optional: Test specific image if provided
            test_image_path = os.environ.get('TEST_IMAGE')
            if test_image_path:
                test_specific_image(model, test_image_path)

            print("\n" + "=" * 70)
            print("TEST COMPLETE")
            print("=" * 70)

        if __name__ == '__main__':
            main()
