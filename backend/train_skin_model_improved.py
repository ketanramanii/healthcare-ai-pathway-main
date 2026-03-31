"""
Improved skin disease classifier training script with data augmentation and fine-tuning.
Optimized for small datasets (30 images per class).
"""

import os
import json
import argparse
import numpy as np
from collections import Counter

import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers
from tensorflow.keras.applications import MobileNetV2
from tensorflow.keras.preprocessing.image import ImageDataGenerator

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DATA_DIR = os.path.join(BASE_DIR, 'skin_data')
MODEL_DIR = os.path.join(BASE_DIR, 'models')
os.makedirs(MODEL_DIR, exist_ok=True)


def parse_args():
    """Parse command-line arguments."""
    p = argparse.ArgumentParser(description='Train skin disease classifier with transfer learning and augmentation')
    p.add_argument('--data_dir', default=DEFAULT_DATA_DIR, help='Path to dataset root (train/ val/ folders)')
    p.add_argument('--img_size', type=int, default=224, help='Input image size')
    p.add_argument('--batch_size', type=int, default=16, help='Batch size (smaller for small datasets)')
    p.add_argument('--epochs', type=int, default=50, help='Training epochs')
    p.add_argument('--lr', type=float, default=1e-4, help='Learning rate')
    p.add_argument('--fine_tune_at', type=int, default=100, help='Unfreeze layers after this index')
    p.add_argument('--output', default=os.path.join(MODEL_DIR, 'skin_model.h5'), help='Output model path')
    return p.parse_args()


def build_model(num_classes, img_size=224, lr=1e-4):
    """Build MobileNetV2 model with custom top layers for skin disease classification."""
    base = MobileNetV2(include_top=False, input_shape=(img_size, img_size, 3), weights='imagenet')
    
    # Custom top layers
    x = base.output
    x = layers.GlobalAveragePooling2D()(x)
    x = layers.Dropout(0.5)(x)
    x = layers.Dense(256, activation='relu')(x)
    x = layers.BatchNormalization()(x)
    x = layers.Dropout(0.4)(x)
    outputs = layers.Dense(num_classes, activation='softmax')(x)
    
    model = keras.Model(inputs=base.input, outputs=outputs)
    model.compile(
        optimizer=keras.optimizers.Adam(learning_rate=lr),
        loss='categorical_crossentropy',
        metrics=['accuracy']
    )
    return model, base


def compute_class_weights_from_dir(train_dir):
    """Compute class weights to handle imbalanced dataset."""
    counts = {}
    for cname in os.listdir(train_dir):
        cpath = os.path.join(train_dir, cname)
        if os.path.isdir(cpath):
            counts[cname] = len([f for f in os.listdir(cpath) if os.path.isfile(os.path.join(cpath, f))])
    
    total = sum(counts.values())
    # Inverse frequency weighting
    weights = {}
    for k, v in counts.items():
        weights[k] = float(total / (v if v > 0 else 1))
    
    return counts, weights


def get_strong_augmentation(img_size=224):
    """Create strong data augmentation for small datasets."""
    train_datagen = ImageDataGenerator(
        rotation_range=40,
        width_shift_range=0.3,
        height_shift_range=0.3,
        shear_range=0.3,
        zoom_range=0.3,
        horizontal_flip=True,
        vertical_flip=True,
        fill_mode='nearest',
        brightness_range=[0.8, 1.2],
        preprocessing_function=lambda x: x / 255.0
    )
    return train_datagen


def train():
    """Train the skin disease classifier."""
    args = parse_args()
    IMG_SIZE = (args.img_size, args.img_size)
    
    train_dir = os.path.join(args.data_dir, 'train')
    val_dir = os.path.join(args.data_dir, 'val')
    
    if not os.path.exists(train_dir):
        raise FileNotFoundError(f'Train directory not found: {train_dir}')
    if not os.path.exists(val_dir):
        raise FileNotFoundError(f'Val directory not found: {val_dir}')
    
    print("=" * 80)
    print("🔬 SKIN DISEASE CLASSIFIER - IMPROVED TRAINING")
    print("=" * 80)
    
    # Load training and validation datasets with strong augmentation
    print(f"\n📂 Loading datasets from {args.data_dir}")
    print(f"   Image size: {IMG_SIZE}")
    print(f"   Batch size: {args.batch_size}")
    
    train_datagen = get_strong_augmentation(args.img_size)
    train_ds = train_datagen.flow_from_directory(
        train_dir,
        target_size=IMG_SIZE,
        batch_size=args.batch_size,
        class_mode='categorical',
        shuffle=True,
        seed=42
    )
    
    val_datagen = ImageDataGenerator(preprocessing_function=lambda x: x / 255.0)
    val_ds = val_datagen.flow_from_directory(
        val_dir,
        target_size=IMG_SIZE,
        batch_size=args.batch_size,
        class_mode='categorical',
        shuffle=False
    )
    
    class_names = sorted(os.listdir(train_dir))
    num_classes = len(class_names)
    print(f"\n✅ Classes detected: {class_names}")
    print(f"   Total classes: {num_classes}")
    
    # Compute class weights
    counts, name_weights = compute_class_weights_from_dir(train_dir)
    name_to_index = {name: idx for idx, name in enumerate(class_names)}
    class_weight = {name_to_index[name]: float(weight) for name, weight in name_weights.items() if name in name_to_index}
    
    print(f"\n⚖️  Class distribution (counts and weights):")
    for name in class_names:
        idx = name_to_index[name]
        print(f"   {name}: {counts[name]} images, weight: {class_weight[idx]:.2f}")
    
    # Build model
    print(f"\n🏗️  Building MobileNetV2 model...")
    model, base = build_model(num_classes, img_size=args.img_size, lr=args.lr)
    print(f"   Model created with {len(base.layers)} base layers")
    
    # Callbacks
    callbacks = []
    
    # ModelCheckpoint: Save best model
    checkpoint_path = args.output
    callbacks.append(keras.callbacks.ModelCheckpoint(
        checkpoint_path,
        monitor='val_accuracy',
        save_best_only=True,
        mode='max',
        verbose=1
    ))
    
    # EarlyStopping: Stop if no improvement
    callbacks.append(keras.callbacks.EarlyStopping(
        monitor='val_accuracy',
        patience=10,
        restore_best_weights=True,
        verbose=1
    ))
    
    # ReduceLROnPlateau: Reduce learning rate if stuck
    callbacks.append(keras.callbacks.ReduceLROnPlateau(
        monitor='val_loss',
        factor=0.5,
        patience=5,
        min_lr=1e-7,
        verbose=1
    ))
    
    # TensorBoard: Monitor training
    tb_logdir = os.path.join(MODEL_DIR, 'logs')
    callbacks.append(keras.callbacks.TensorBoard(log_dir=tb_logdir, histogram_freq=1))
    
    # ========== PHASE 1: Train with frozen base ==========
    print(f"\n" + "=" * 80)
    print("PHASE 1: Initial Training (Base Frozen)")
    print("=" * 80)
    
    for layer in base.layers:
        layer.trainable = False
    
    model.compile(
        optimizer=keras.optimizers.Adam(learning_rate=args.lr),
        loss='categorical_crossentropy',
        metrics=['accuracy']
    )
    
    steps_per_epoch = train_ds.samples // args.batch_size
    validation_steps = val_ds.samples // args.batch_size
    
    history1 = model.fit(
        train_ds,
        steps_per_epoch=steps_per_epoch,
        validation_data=val_ds,
        validation_steps=validation_steps,
        epochs=args.epochs,
        callbacks=callbacks,
        class_weight=class_weight,
        verbose=1
    )
    
    # ========== PHASE 2: Fine-tuning ==========
    print(f"\n" + "=" * 80)
    print("PHASE 2: Fine-Tuning (Partial Base Unfrozen)")
    print("=" * 80)
    
    # Unfreeze upper layers for fine-tuning
    for layer in base.layers[:args.fine_tune_at]:
        layer.trainable = False
    for layer in base.layers[args.fine_tune_at:]:
        layer.trainable = True
    
    # Lower learning rate for fine-tuning
    model.compile(
        optimizer=keras.optimizers.Adam(learning_rate=args.lr / 10),
        loss='categorical_crossentropy',
        metrics=['accuracy']
    )
    
    ft_epochs = max(10, args.epochs // 3)
    history2 = model.fit(
        train_ds,
        steps_per_epoch=steps_per_epoch,
        validation_data=val_ds,
        validation_steps=validation_steps,
        epochs=ft_epochs,
        callbacks=callbacks,
        class_weight=class_weight,
        verbose=1
    )
    
    # Save final model
    print(f"\n" + "=" * 80)
    print("💾 Saving Model and Class Map")
    print("=" * 80)
    
    print(f"   Saving model to: {args.output}")
    model.save(args.output)
    
    class_map_path = os.path.join(MODEL_DIR, 'skin_classes.json')
    print(f"   Saving class map to: {class_map_path}")
    with open(class_map_path, 'w', encoding='utf-8') as f:
        json.dump({name: idx for idx, name in enumerate(class_names)}, f, indent=2)
    
    print(f"\n✅ Training Complete!")
    print(f"   Model: {checkpoint_path}")
    print(f"   Classes: {class_map_path}")
    print("=" * 80)


if __name__ == '__main__':
    train()
