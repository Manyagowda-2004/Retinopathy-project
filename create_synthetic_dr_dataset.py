"""
Create Synthetic Diabetic Retinopathy Dataset for Testing
Generates sample DR fundus images to test the training pipeline
"""

import os
import numpy as np
import cv2
from PIL import Image, ImageDraw
import random

print("="*80)
print("SYNTHETIC DR DATASET GENERATOR")
print("="*80)
print("\nThis will create a test dataset with synthetic DR images")
print("Use this to verify training works before using real images\n")

# Create dataset directory
DATASET_DIR = 'synthetic_dr_dataset'
IMAGES_PER_CLASS = 20  # 20 images per class for testing

if not os.path.exists(DATASET_DIR):
    os.makedirs(DATASET_DIR)

CLASS_NAMES = ['Healthy', 'Mild DR', 'Moderate DR', 'Proliferate DR', 'Severe DR']

for class_name in CLASS_NAMES:
    class_dir = os.path.join(DATASET_DIR, class_name)
    if not os.path.exists(class_dir):
        os.makedirs(class_dir)

print(f"Creating synthetic images in: {DATASET_DIR}/\n")

def create_healthy_fundus():
    """Create synthetic healthy retina image"""
    img = Image.new('RGB', (256, 256), color='black')
    pixels = img.load()
    draw = ImageDraw.Draw(img)
    
    # Create orange/reddish retinal background
    for x in range(256):
        for y in range(256):
            # Distance from center
            dist = np.sqrt((x - 128)**2 + (y - 128)**2)
            if dist < 100:
                # Gradual red-orange gradient
                intensity = int(150 + 50 * (1 - dist/100))
                pixels[x, y] = (intensity, int(intensity * 0.6), int(intensity * 0.2))
    
    # Draw optic disc (bright circular area)
    optic_disc_pos = (80, 100)
    draw.ellipse([
        optic_disc_pos[0] - 30,
        optic_disc_pos[1] - 30,
        optic_disc_pos[0] + 30,
        optic_disc_pos[1] + 30
    ], fill=(200, 180, 150))
    
    # Draw blood vessels
    draw.line([(80, 70), (80, 50), (100, 40)], fill=(80, 20, 10), width=2)
    draw.line([(80, 130), (80, 180), (70, 200)], fill=(80, 20, 10), width=2)
    draw.line([(50, 100), (20, 100)], fill=(80, 20, 10), width=2)
    draw.line([(110, 100), (180, 100)], fill=(80, 20, 10), width=2)
    
    # Draw macula (dark area near center)
    draw.ellipse([150, 120, 180, 150], fill=(80, 40, 20))
    
    return np.array(img)

def create_mild_dr_fundus():
    """Create synthetic mild DR image"""
    img = Image.new('RGB', (256, 256), color='black')
    pixels = img.load()
    draw = ImageDraw.Draw(img)
    
    # Base retinal background
    for x in range(256):
        for y in range(256):
            dist = np.sqrt((x - 128)**2 + (y - 128)**2)
            if dist < 100:
                intensity = int(140 + 50 * (1 - dist/100))
                pixels[x, y] = (intensity, int(intensity * 0.5), int(intensity * 0.1))
    
    # Optic disc
    draw.ellipse([50, 70, 110, 130], fill=(190, 160, 130))
    
    # Blood vessels
    draw.line([(80, 40), (80, 20)], fill=(60, 15, 5), width=3)
    draw.line([(80, 140), (80, 200)], fill=(60, 15, 5), width=3)
    draw.line([(40, 100), (10, 100)], fill=(60, 15, 5), width=3)
    draw.line([(120, 100), (200, 100)], fill=(60, 15, 5), width=3)
    
    # Add microaneurysms (small red dots - mild bleeding)
    for _ in range(8):
        x = random.randint(100, 220)
        y = random.randint(60, 200)
        draw.ellipse([x, y, x+3, y+3], fill=(200, 50, 50))
    
    # Macula
    draw.ellipse([150, 120, 180, 150], fill=(70, 30, 10))
    
    return np.array(img)

def create_moderate_dr_fundus():
    """Create synthetic moderate DR image"""
    img = Image.new('RGB', (256, 256), color='black')
    pixels = img.load()
    draw = ImageDraw.Draw(img)
    
    # Base retinal background
    for x in range(256):
        for y in range(256):
            dist = np.sqrt((x - 128)**2 + (y - 128)**2)
            if dist < 100:
                intensity = int(120 + 40 * (1 - dist/100))
                pixels[x, y] = (intensity, int(intensity * 0.4), int(intensity * 0.05))
    
    # Optic disc
    draw.ellipse([50, 70, 110, 130], fill=(170, 130, 90))
    
    # Blood vessels with changes
    draw.line([(80, 40), (80, 20)], fill=(50, 10, 5), width=4)
    draw.line([(80, 140), (80, 200)], fill=(50, 10, 5), width=4)
    draw.line([(40, 100), (10, 100)], fill=(50, 10, 5), width=4)
    draw.line([(120, 100), (200, 100)], fill=(50, 10, 5), width=4)
    
    # More microaneurysms
    for _ in range(15):
        x = random.randint(80, 230)
        y = random.randint(40, 210)
        draw.ellipse([x, y, x+4, y+4], fill=(220, 60, 60))
    
    # Add hemorrhages (larger red spots)
    for _ in range(5):
        x = random.randint(100, 200)
        y = random.randint(80, 200)
        draw.ellipse([x, y, x+8, y+8], fill=(180, 30, 30))
    
    # Hard exudates (bright yellow spots)
    for _ in range(6):
        x = random.randint(100, 220)
        y = random.randint(60, 200)
        draw.ellipse([x, y, x+5, y+5], fill=(250, 220, 60))
    
    # Macula with damage
    draw.ellipse([150, 120, 180, 150], fill=(50, 20, 5))
    
    return np.array(img)

def create_proliferate_dr_fundus():
    """Create synthetic proliferate DR image"""
    img = Image.new('RGB', (256, 256), color='black')
    pixels = img.load()
    draw = ImageDraw.Draw(img)
    
    # Darkened retinal background
    for x in range(256):
        for y in range(256):
            dist = np.sqrt((x - 128)**2 + (y - 128)**2)
            if dist < 100:
                intensity = int(100 + 30 * (1 - dist/100))
                pixels[x, y] = (intensity, int(intensity * 0.3), int(intensity * 0.02))
    
    # Optic disc with abnormalities
    draw.ellipse([50, 70, 110, 130], fill=(150, 100, 60))
    
    # Abnormal blood vessels
    for _ in range(15):
        x1 = random.randint(50, 200)
        y1 = random.randint(40, 220)
        x2 = x1 + random.randint(-20, 20)
        y2 = y1 + random.randint(-20, 20)
        draw.line([(x1, y1), (x2, y2)], fill=(200, 100, 100), width=2)
    
    # Many microaneurysms
    for _ in range(25):
        x = random.randint(60, 240)
        y = random.randint(30, 220)
        draw.ellipse([x, y, x+5, y+5], fill=(240, 50, 50))
    
    # Large hemorrhages
    for _ in range(8):
        x = random.randint(80, 220)
        y = random.randint(60, 210)
        draw.ellipse([x, y, x+12, y+12], fill=(150, 20, 20))
    
    # Many hard exudates
    for _ in range(12):
        x = random.randint(80, 230)
        y = random.randint(40, 210)
        draw.ellipse([x, y, x+6, y+6], fill=(255, 230, 80))
    
    # Neovascularization (new abnormal vessels)
    for _ in range(10):
        x1 = random.randint(100, 180)
        y1 = random.randint(80, 180)
        for _ in range(3):
            x2 = x1 + random.randint(-15, 15)
            y2 = y1 + random.randint(-15, 15)
            draw.line([(x1, y1), (x2, y2)], fill=(220, 120, 120), width=1)
            x1, y1 = x2, y2
    
    # Macula heavily damaged
    draw.ellipse([150, 120, 180, 150], fill=(30, 10, 0))
    
    return np.array(img)

def create_severe_dr_fundus():
    """Create synthetic severe DR image"""
    img = Image.new('RGB', (256, 256), color='black')
    pixels = img.load()
    draw = ImageDraw.Draw(img)
    
    # Very darkened background
    for x in range(256):
        for y in range(256):
            dist = np.sqrt((x - 128)**2 + (y - 128)**2)
            if dist < 100:
                intensity = int(80 + 20 * (1 - dist/100))
                pixels[x, y] = (intensity, int(intensity * 0.2), 0)
    
    # Blurred optic disc
    draw.ellipse([50, 70, 110, 130], fill=(100, 50, 20))
    
    # Severely abnormal vessels
    for _ in range(20):
        x1 = random.randint(40, 220)
        y1 = random.randint(30, 230)
        x2 = x1 + random.randint(-30, 30)
        y2 = y1 + random.randint(-30, 30)
        draw.line([(x1, y1), (x2, y2)], fill=(200, 80, 80), width=3)
    
    # Extensive microaneurysms
    for _ in range(35):
        x = random.randint(50, 245)
        y = random.randint(20, 235)
        draw.ellipse([x, y, x+6, y+6], fill=(255, 40, 40))
    
    # Large hemorrhages throughout
    for _ in range(12):
        x = random.randint(60, 230)
        y = random.randint(50, 220)
        draw.ellipse([x, y, x+15, y+15], fill=(120, 10, 10))
    
    # Extensive hard exudates
    for _ in range(18):
        x = random.randint(60, 240)
        y = random.randint(30, 220)
        draw.ellipse([x, y, x+7, y+7], fill=(255, 240, 100))
    
    # Dense neovascularization (proliferative)
    for _ in range(15):
        x1 = random.randint(80, 200)
        y1 = random.randint(60, 200)
        for _ in range(4):
            x2 = x1 + random.randint(-20, 20)
            y2 = y1 + random.randint(-20, 20)
            draw.line([(x1, y1), (x2, y2)], fill=(230, 100, 100), width=2)
            x1, y1 = x2, y2
    
    # Severely damaged macula
    draw.ellipse([150, 120, 180, 150], fill=(20, 0, 0))
    
    # Add some vitreous hemorrhage effect (dark spots)
    for _ in range(8):
        x = random.randint(50, 240)
        y = random.randint(30, 230)
        draw.ellipse([x, y, x+20, y+20], fill=(30, 10, 0))
    
    return np.array(img)

# Generate images
generators = [
    create_healthy_fundus,
    create_mild_dr_fundus,
    create_moderate_dr_fundus,
    create_proliferate_dr_fundus,
    create_severe_dr_fundus
]

print(f"Generating {IMAGES_PER_CLASS} synthetic images per class...\n")

for class_idx, (class_name, generator) in enumerate(zip(CLASS_NAMES, generators)):
    class_dir = os.path.join(DATASET_DIR, class_name)
    
    print(f"Creating {class_name}/ images:", end=" ")
    
    for i in range(IMAGES_PER_CLASS):
        # Generate base image
        fundus_img = generator()
        
        # Add random variations
        # Add some Gaussian noise
        noise = np.random.normal(0, 5, fundus_img.shape)
        fundus_img = np.clip(fundus_img + noise, 0, 255).astype(np.uint8)
        
        # Random brightness adjustment
        brightness = random.uniform(0.9, 1.1)
        fundus_img = np.clip(fundus_img * brightness, 0, 255).astype(np.uint8)
        
        # Save image
        img_path = os.path.join(class_dir, f'{class_name.replace(" ", "_")}_{i+1:02d}.jpg')
        cv2.imwrite(img_path, cv2.cvtColor(fundus_img, cv2.COLOR_RGB2BGR))
        
        print(".", end="", flush=True)
    
    print(f" ✓ ({IMAGES_PER_CLASS} images)")

print("\n" + "="*80)
print("SYNTHETIC DATASET CREATED SUCCESSFULLY!")
print("="*80)

print(f"\nDataset location: {DATASET_DIR}/")
print(f"Total images: {IMAGES_PER_CLASS * len(CLASS_NAMES)}")
print("\nFolder structure:")
for class_name in CLASS_NAMES:
    class_dir = os.path.join(DATASET_DIR, class_name)
    count = len(os.listdir(class_dir))
    print(f"  {class_name}: {count} images")

print("\n" + "="*80)
print("NEXT STEPS:")
print("="*80)
print(f"\n1. Run training: python train_model_fresh.py")
print(f"2. When prompted, enter dataset path: {DATASET_DIR}")
print(f"3. Wait for training to complete")
print(f"4. Restart Flask: python main.py")
print(f"\n✓ Use this to verify training pipeline works!")
print("✓ After confirming, use REAL DR images for production model")
