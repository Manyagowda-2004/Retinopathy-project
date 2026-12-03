"""
DR Dataset Organizer - Helper script to organize images into class folders.
Use this if your images are in a single folder and need to be sorted by DR stage.
"""

import os
import shutil
from pathlib import Path

def create_dr_folder_structure(base_path):
    """Create the DR dataset folder structure."""
    
    class_names = ['Healthy', 'Mild DR', 'Moderate DR', 'Proliferate DR', 'Severe DR']
    
    print("Creating DR dataset folder structure...")
    print(f"Base path: {base_path}\n")
    
    for class_name in class_names:
        class_path = os.path.join(base_path, class_name)
        os.makedirs(class_path, exist_ok=True)
        print(f"✓ Created: {class_path}")
    
    print("\n✓ Folder structure created successfully!")
    print(f"\nNow, move your retinal fundus images into the appropriate folders:")
    for class_name in class_names:
        print(f"  - {class_name}/")

def verify_dataset_structure(base_path):
    """Verify the dataset structure and show statistics."""
    
    class_names = ['Healthy', 'Mild DR', 'Moderate DR', 'Proliferate DR', 'Severe DR']
    image_extensions = ('.jpg', '.jpeg', '.png', '.bmp', '.gif')
    
    print("\nDataset Structure Verification")
    print("=" * 60)
    
    total_images = 0
    class_counts = {}
    
    for class_name in class_names:
        class_path = os.path.join(base_path, class_name)
        
        if os.path.exists(class_path):
            # Count images
            image_files = [f for f in os.listdir(class_path) 
                          if f.lower().endswith(image_extensions)]
            count = len(image_files)
            class_counts[class_name] = count
            total_images += count
            
            status = "✓" if count > 0 else "⚠"
            print(f"{status} {class_name:20s}: {count:4d} images")
        else:
            print(f"❌ {class_name:20s}: FOLDER NOT FOUND")
    
    print("=" * 60)
    print(f"Total images: {total_images}")
    
    if total_images > 0:
        print(f"\nClass Distribution:")
        for class_name, count in class_counts.items():
            if total_images > 0:
                percentage = (count / total_images) * 100
                bar_length = int(percentage / 5)
                bar = '█' * bar_length
                print(f"  {class_name:20s}: {bar} {percentage:5.1f}% ({count:4d})")
        
        # Check balance
        print(f"\nBalance Analysis:")
        if class_counts:
            min_class = min(class_counts.values())
            max_class = max(class_counts.values())
            if min_class > 0:
                imbalance_ratio = max_class / min_class
                if imbalance_ratio > 2:
                    print(f"⚠️  Warning: Dataset is imbalanced (ratio: {imbalance_ratio:.2f}x)")
                    print(f"   Consider collecting more data for classes with fewer samples")
                else:
                    print(f"✓ Dataset is well-balanced (ratio: {imbalance_ratio:.2f}x)")
        
        # Minimum requirement check
        print(f"\nMinimum Requirements:")
        min_required = 50
        if total_images >= min_required * 5:
            print(f"✓ Sufficient total images (need ≥{min_required*5}, have {total_images})")
        else:
            print(f"⚠️  Low total images (need ≥{min_required*5}, have {total_images})")
        
        # Per-class check
        all_sufficient = all(count >= 50 for count in class_counts.values())
        if all_sufficient:
            print(f"✓ All classes have ≥50 images")
        else:
            print(f"⚠️  Some classes have <50 images (need at least 50 per class)")
    
    return total_images > 0

def main():
    """Main function."""
    
    print("=" * 60)
    print("DIABETIC RETINOPATHY DATASET ORGANIZER")
    print("=" * 60)
    
    # Get dataset path from user
    print("\nEnter the path where you want to create/verify the dataset:")
    print("Example: C:\\Users\\Dhananjaya\\Desktop\\dr_dataset")
    
    base_path = input("\nPath: ").strip('"')  # Remove quotes if pasted with them
    
    # Check if path exists
    if not os.path.exists(base_path):
        print(f"\n📁 Path doesn't exist. Creating: {base_path}")
        os.makedirs(base_path, exist_ok=True)
    
    # Create folder structure
    create_dr_folder_structure(base_path)
    
    # Verify
    has_images = verify_dataset_structure(base_path)
    
    print("\n" + "=" * 60)
    print("NEXT STEPS:")
    print("=" * 60)
    
    if not has_images:
        print("\n1. Add your retinal fundus images to the folders:")
        print("   - Healthy/         (retinal images without DR)")
        print("   - Mild DR/         (mild diabetic retinopathy)")
        print("   - Moderate DR/     (moderate diabetic retinopathy)")
        print("   - Proliferate DR/  (proliferative DR)")
        print("   - Severe DR/       (severe DR)")
        print("\n2. Recommended: At least 50-100 images per class")
        print("\n3. Then run this script again to verify")
    else:
        print("\n✓ Dataset is ready for training!")
        print("\n1. Open train_model.ipynb")
        print("2. Update Cell 3: DATA_DIR = r'" + base_path + "'")
        print("3. Run all cells to train the model")
    
    print("\n" + "=" * 60)

if __name__ == '__main__':
    main()
