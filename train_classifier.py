"""train_classifier.py

Training script for DR classification using transfer learning (MobileNetV2).

This script expects a directory structure like:

    diabetic_retinopathy_kaggle_data/
        Healthy/
        Mild DR/
        Moderate DR/
        Proliferate DR/
        Severe DR/

It will create a small transfer-learning model and save it as `diabetic_Retina.h5`.

Note: training requires adequate GPU or will be slow on CPU. Adjust epochs/batch-size.
"""

import os
import argparse
import tensorflow as tf
from tensorflow.keras import layers, models
from tensorflow.keras.applications import MobileNetV2
from tensorflow.keras.preprocessing.image import ImageDataGenerator


def build_transfer_model(input_shape=(224, 224, 3), num_classes=5):
    base = MobileNetV2(include_top=False, weights='imagenet', input_shape=input_shape, pooling='avg')
    base.trainable = False

    x = layers.Dense(512, activation='relu')(base.output)
    x = layers.Dropout(0.4)(x)
    out = layers.Dense(num_classes, activation='softmax')(x)

    model = models.Model(inputs=base.input, outputs=out)
    model.compile(optimizer=tf.keras.optimizers.Adam(1e-4), loss='categorical_crossentropy', metrics=['accuracy'])
    return model


def train(data_dir, epochs=10, batch_size=16, img_size=224, output='diabetic_Retina.h5'):
    datagen = ImageDataGenerator(
        rescale=1./255,
        validation_split=0.15,
        rotation_range=15,
        width_shift_range=0.1,
        height_shift_range=0.1,
        horizontal_flip=True,
    )

    train_gen = datagen.flow_from_directory(
        data_dir,
        target_size=(img_size, img_size),
        batch_size=batch_size,
        class_mode='categorical',
        subset='training'
    )

    val_gen = datagen.flow_from_directory(
        data_dir,
        target_size=(img_size, img_size),
        batch_size=batch_size,
        class_mode='categorical',
        subset='validation'
    )

    num_classes = train_gen.num_classes
    model = build_transfer_model(input_shape=(img_size, img_size, 3), num_classes=num_classes)

    callbacks = [
        tf.keras.callbacks.ModelCheckpoint(output, save_best_only=True, monitor='val_loss'),
        tf.keras.callbacks.ReduceLROnPlateau(patience=3, factor=0.5, verbose=1),
    ]

    model.fit(
        train_gen,
        validation_data=val_gen,
        epochs=epochs,
        callbacks=callbacks
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--data-dir', default='diabetic_retinopathy_kaggle_data')
    parser.add_argument('--epochs', type=int, default=8)
    parser.add_argument('--batch-size', type=int, default=16)
    parser.add_argument('--img-size', type=int, default=224)
    parser.add_argument('--output', default='diabetic_Retina.h5')

    args = parser.parse_args()

    if not os.path.exists(args.data_dir):
        print(f"Data directory not found: {args.data_dir}")
        return

    train(args.data_dir, epochs=args.epochs, batch_size=args.batch_size, img_size=args.img_size, output=args.output)


if __name__ == '__main__':
    main()
