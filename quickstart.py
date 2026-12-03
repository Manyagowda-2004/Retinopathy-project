#!/usr/bin/env python3
"""
🚀 QUICK START - Kaggle DR Prediction System
One command to test everything!
"""

import os
import sys
import subprocess

def main():
    print("""
╔══════════════════════════════════════════════════════════════════════════════╗
║         🚀 KAGGLE DR PREDICTION SYSTEM - QUICK START                         ║
╚══════════════════════════════════════════════════════════════════════════════╝
""")
    
    # Step 1: Check prerequisites
    print("📋 Step 1: Checking prerequisites...")
    print("─" * 80)
    
    prerequisites = {
        'diabetic_Retina.h5': 'Trained model',
        'advanced_dr_predictor.py': 'Advanced predictor',
        'test_kaggle_predictions.py': 'Test script',
        'main.py': 'Flask app',
    }
    
    missing = []
    for file, desc in prerequisites.items():
        if os.path.exists(file):
            print(f"✅ {desc:30} {file}")
        else:
            print(f"❌ {desc:30} {file} (MISSING)")
            missing.append(file)
    
    if missing:
        print(f"\n⚠️  Missing files: {', '.join(missing)}")
        print("\nTo fix:")
        print("1. Run: python train_from_kaggle.py")
        print("2. Wait for training to complete")
        return
    
    # Step 2: Test predictions
    print("\n📊 Step 2: Testing predictions on Kaggle images...")
    print("─" * 80)
    
    if os.path.exists('test_kaggle_predictions.py'):
        result = subprocess.run([sys.executable, 'test_kaggle_predictions.py'],
                              capture_output=True, text=True, timeout=120)
        
        # Show last 30 lines of output
        lines = result.stdout.split('\n')
        for line in lines[-30:]:
            if line.strip():
                print(line)
        
        if result.returncode != 0 and result.stderr:
            print("Error output:")
            print(result.stderr[-500:])
    
    # Step 3: Verify no false Healthy
    print("\n🔍 Step 3: Verifying no false Healthy classifications...")
    print("─" * 80)
    
    try:
        from advanced_dr_predictor import DRPredictor
        from pathlib import Path
        
        predictor = DRPredictor('diabetic_Retina.h5')
        
        # Quick test on diseased images
        diseased_classes = ['Moderate DR', 'Proliferate DR', 'Severe DR']
        kaggle_dir = 'diabetic_retinopathy_kaggle_data'
        
        if os.path.exists(kaggle_dir):
            false_healthy = 0
            total = 0
            
            for class_name in diseased_classes:
                class_path = os.path.join(kaggle_dir, class_name)
                if os.path.exists(class_path):
                    images = list(Path(class_path).glob('*.jpg'))[:3]
                    
                    for img_path in images:
                        result = predictor.predict(str(img_path), verbose=False)
                        total += 1
                        
                        if result['class'] == 'Healthy':
                            false_healthy += 1
                            print(f"❌ {class_name} → Healthy (WRONG!)")
                        else:
                            print(f"✅ {class_name} → {result['class']} ({result['confidence_pct']})")
            
            if false_healthy == 0 and total > 0:
                print(f"\n✅ PASS: No false Healthy classifications in {total} diseased images!")
            elif total == 0:
                print("⚠️  No diseased images found for testing")
            else:
                print(f"\n❌ FAIL: {false_healthy}/{total} false positive Healthy classifications")
        else:
            print("⚠️  Kaggle data directory not found")
    
    except Exception as e:
        print(f"Error during verification: {e}")
    
    # Step 4: Instructions for deployment
    print("\n✨ Step 4: Ready for deployment!")
    print("─" * 80)
    
    print("""
NEXT STEPS:

1️⃣  Start Flask server:
    python main.py

2️⃣  Open in browser:
    http://127.0.0.1:5000

3️⃣  Upload DR images and test predictions

EXPECTED RESULTS:

✓ Healthy images → "Healthy"
✓ Mild DR → "Mild DR"  
✓ Moderate DR → "Moderate DR"
✓ Proliferate DR → "Proliferate DR" (NOT Moderate!)
✓ Severe DR → "Severe DR"

FEATURES INCLUDED:

✅ Advanced validation (no false Healthy)
✅ Confidence thresholds per DR stage
✅ Risk assessment
✅ Clinical recommendations
✅ Top-3 predictions shown
✅ Batch processing support

TESTING:

Run tests anytime:
    python complete_test_suite.py

Test specific image:
    python test_kaggle_predictions.py

HELP:

See these files for more details:
    KAGGLE_PREDICTIONS_GUIDE.md  - Complete guide
    PREDICTOR_EXAMPLES.py         - Usage examples
    advanced_dr_predictor.py      - Implementation

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Ready? Let's deploy! 🚀

    python main.py

""")

if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nAborted by user.")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
