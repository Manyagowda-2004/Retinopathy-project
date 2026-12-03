"""predict_cli.py

Command-line predictor: load model, run prediction on an image, and
produce a progression estimate using `progression.predict_progression`.

Usage (example):
    python predict_cli.py path/to/image.jpg

Optional environment variables:
    TEST_IMAGE - path to image if not provided as arg
"""

import os
import sys
import json

from tensorflow.keras.models import load_model

try:
    from advanced_dr_predictor import DRPredictor
except Exception:
    DRPredictor = None

from progression import predict_progression


def load_classifier(model_path='diabetic_Retina.h5'):
    if not os.path.exists(model_path):
        raise FileNotFoundError(f"Model not found: {model_path}")
    # Use compile=False to avoid legacy optimizer issues
    model = load_model(model_path, compile=False)
    return model


def main():
    img_path = None
    if len(sys.argv) >= 2:
        img_path = sys.argv[1]
    else:
        img_path = os.environ.get('TEST_IMAGE')

    if not img_path:
        print('Usage: python predict_cli.py path/to/image.jpg')
        return

    if not os.path.exists(img_path):
        print(f'File not found: {img_path}')
        return

    model_path = 'diabetic_Retina.h5'
    try:
        model = load_classifier(model_path)
    except Exception as e:
        print(f'Error loading model: {e}')
        return

    # Prefer using advanced predictor if available
    if DRPredictor:
        predictor = DRPredictor(model_path)
        pred = predictor.predict(img_path)
        # pred should contain 'top_idx' and 'class' keys
        top_idx = pred.get('top_idx')
        class_name = pred.get('class')
        confidence = pred.get('confidence')
    else:
        # Fallback: raw model prediction
        from test_kaggle_predictions import predict_image, CLASS_NAMES
        res = predict_image(model, img_path)
        top_idx = res['top_idx']
        class_name = res['class']
        confidence = res['confidence']

    # Optionally collect simple risk factors from env vars
    risk = {}
    hba1c = os.environ.get('HB_A1C')
    if hba1c:
        try:
            risk['hba1c'] = float(hba1c)
        except Exception:
            pass

    duration = os.environ.get('DIABETES_YEARS')
    if duration:
        try:
            risk['diabetes_duration_years'] = float(duration)
        except Exception:
            pass

    progression = predict_progression(top_idx, risk)

    out = {
        'image': os.path.basename(img_path),
        'predicted_stage': class_name,
        'confidence': confidence,
        'progression': progression,
    }

    # Print JSON to ease parsing by other programs; keep ASCII-only
    print(json.dumps(out, ensure_ascii=True, indent=2))


if __name__ == '__main__':
    main()
