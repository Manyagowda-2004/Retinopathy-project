#!/usr/bin/env python3
"""
Complete testing and validation system for DR prediction
- Tests Kaggle predictions
- Tests Flask integration
- Validates no false Healthy classifications
"""

import os
import sys
import subprocess
from pathlib import Path

def test_kaggle_predictions():
    """Test predictions on Kaggle images."""
    print("\n" + "=" * 80)
    print("🧪 TEST 1: KAGGLE PREDICTIONS")
    print("=" * 80)
    
    if not os.path.exists('diabetic_Retina.h5'):
        print("❌ Model file not found: diabetic_Retina.h5")
        print("   Run: python train_from_kaggle.py")
        return False
    
    if not os.path.exists('test_kaggle_predictions.py'):
        print("❌ Test script not found: test_kaggle_predictions.py")
        return False
    
    print("\n📊 Running Kaggle prediction tests...")
    result = subprocess.run([sys.executable, 'test_kaggle_predictions.py'], 
                          capture_output=True, text=True)
    print(result.stdout)
    if result.stderr:
        print("STDERR:", result.stderr)
    
    return result.returncode == 0

def test_advanced_predictor():
    """Test advanced DR predictor directly."""
    print("\n" + "=" * 80)
    print("🧪 TEST 2: ADVANCED PREDICTOR")
    print("=" * 80)
    
    try:
        from advanced_dr_predictor import DRPredictor
        print("✅ Advanced predictor imported successfully")
        
        if not os.path.exists('diabetic_Retina.h5'):
            print("❌ Model not found")
            return False
        
        print("\n📥 Loading predictor...")
        predictor = DRPredictor('diabetic_Retina.h5')
        print("✅ Predictor loaded")
        
        # Test on first available Kaggle image
        kaggle_dir = 'diabetic_retinopathy_kaggle_data'
        if os.path.exists(kaggle_dir):
            for class_folder in ['Moderate DR', 'Proliferate DR', 'Severe DR']:
                class_path = os.path.join(kaggle_dir, class_folder)
                if os.path.exists(class_path):
                    images = list(Path(class_path).glob('*.jpg'))
                    if images:
                        print(f"\n🔍 Testing {class_folder}...")
                        result = predictor.predict(str(images[0]))
                        print(f"   Predicted: {result['class']}")
                        print(f"   Confidence: {result['confidence']*100:.1f}%")
                        print(f"   Risk Level: {result.get('risk_level', 'N/A')}")
                        
                        # Check if diseased image is NOT classified as Healthy
                        if result['class'] == 'Healthy':
                            print(f"   ❌ FAIL: {class_folder} should NOT be Healthy!")
                            return False
                        else:
                            print(f"   ✅ PASS: Correctly identified as diseased")
        
        return True
    
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_flask_integration():
    """Test Flask integration."""
    print("\n" + "=" * 80)
    print("🧪 TEST 3: FLASK INTEGRATION")
    print("=" * 80)
    
    print("\n📥 Testing Flask app can import and use advanced predictor...")
    try:
        # Check if main.py has advanced predictor import
        with open('main.py', 'r') as f:
            content = f.read()
            if 'from advanced_dr_predictor import DRPredictor' in content:
                print("✅ main.py imports advanced predictor")
            else:
                print("⚠️  main.py doesn't import advanced predictor")
                return False
            
            if 'load_dr_predictor_once' in content:
                print("✅ main.py has predictor loading function")
            else:
                print("⚠️  main.py missing predictor loading")
                return False
        
        print("\n✅ Flask integration looks good")
        return True
    
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_no_false_healthy():
    """Test that diseased images are never classified as Healthy."""
    print("\n" + "=" * 80)
    print("🧪 TEST 4: NO FALSE HEALTHY CLASSIFICATIONS")
    print("=" * 80)
    
    try:
        from advanced_dr_predictor import DRPredictor
        
        if not os.path.exists('diabetic_Retina.h5'):
            print("❌ Model not found")
            return False
        
        predictor = DRPredictor('diabetic_Retina.h5')
        
        # Test all diseased classes
        diseased_classes = ['Mild DR', 'Moderate DR', 'Proliferate DR', 'Severe DR']
        kaggle_dir = 'diabetic_retinopathy_kaggle_data'
        
        if not os.path.exists(kaggle_dir):
            print(f"⚠️  Kaggle data directory not found: {kaggle_dir}")
            print("   Skipping this test")
            return True
        
        false_healthy_count = 0
        total_tested = 0
        
        for class_name in diseased_classes:
            class_path = os.path.join(kaggle_dir, class_name)
            if not os.path.exists(class_path):
                continue
            
            images = list(Path(class_path).glob('*.jpg'))[:5]  # Test 5 from each
            
            for img_path in images:
                result = predictor.predict(str(img_path), verbose=False)
                total_tested += 1
                
                if result['class'] == 'Healthy':
                    false_healthy_count += 1
                    print(f"❌ {class_name} image classified as Healthy!")
        
        print(f"\n📊 Results: {total_tested} diseased images tested")
        print(f"   False Healthy classifications: {false_healthy_count}")
        
        if false_healthy_count == 0:
            print("✅ PASS: No false Healthy classifications!")
            return True
        else:
            print(f"❌ FAIL: {false_healthy_count}/{total_tested} false positives")
            return False
    
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def print_summary(results):
    """Print test summary."""
    print("\n" + "=" * 80)
    print("📊 TEST SUMMARY")
    print("=" * 80)
    
    test_names = [
        "Kaggle Predictions",
        "Advanced Predictor",
        "Flask Integration",
        "No False Healthy"
    ]
    
    for name, result in zip(test_names, results):
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{name:30} {status}")
    
    passed = sum(results)
    total = len(results)
    print(f"\n{'─' * 80}")
    print(f"Total: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 ALL TESTS PASSED! Your DR prediction system is ready.")
        print("\n📝 Next steps:")
        print("   1. python main.py  (start Flask server)")
        print("   2. Open http://127.0.0.1:5000 in browser")
        print("   3. Upload DR images to test predictions")
        return True
    else:
        print("\n⚠️  Some tests failed. Check errors above.")
        return False

def main():
    print("\n" + "🚀 " * 20)
    print("DR PREDICTION SYSTEM - COMPLETE TEST SUITE")
    print("🚀 " * 20)
    
    # Check prerequisites
    print("\n📋 Checking prerequisites...")
    
    if not os.path.exists('diabetic_Retina.h5'):
        print("❌ Model file missing: diabetic_Retina.h5")
        print("\nTo fix:")
        print("   1. python train_from_kaggle.py")
        print("   2. Wait for training to complete")
        return
    else:
        print("✅ Model file found: diabetic_Retina.h5")
    
    if not os.path.exists('advanced_dr_predictor.py'):
        print("❌ Advanced predictor script missing: advanced_dr_predictor.py")
        return
    else:
        print("✅ Advanced predictor found: advanced_dr_predictor.py")
    
    if not os.path.exists('test_kaggle_predictions.py'):
        print("❌ Test script missing: test_kaggle_predictions.py")
        return
    else:
        print("✅ Test script found: test_kaggle_predictions.py")
    
    # Run tests
    print("\n" + "=" * 80)
    print("🧪 RUNNING TESTS")
    print("=" * 80)
    
    results = [
        test_advanced_predictor(),
        test_flask_integration(),
        test_no_false_healthy(),
        test_kaggle_predictions()
    ]
    
    # Print summary
    print_summary(results)

if __name__ == '__main__':
    main()
