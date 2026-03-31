import os
from tensorflow.keras.applications import MobileNetV2
from tensorflow.keras.layers import GlobalAveragePooling2D, Dense, Dropout
from tensorflow.keras.models import Model
from tensorflow.keras.preprocessing.image import ImageDataGenerator
from tensorflow.keras.optimizers import Adam

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, 'skin_data')
MODEL_DIR = os.path.join(BASE_DIR, 'models')
os.makedirs(MODEL_DIR, exist_ok=True)
MODEL_PATH = os.path.join(MODEL_DIR, 'skin_model.h5')

IMG_SIZE = (224, 224)
BATCH_SIZE = 16
EPOCHS = 6

def build_model(num_classes):
    base = MobileNetV2(include_top=False, input_shape=(IMG_SIZE[0], IMG_SIZE[1], 3), weights='imagenet')
    x = base.output
    x = GlobalAveragePooling2D()(x)
    x = Dropout(0.3)(x)
    x = Dense(128, activation='relu')(x)
    out = Dense(num_classes, activation='softmax')(x)
    import os
    import json
    import argparse
    from collections import Counter

    import tensorflow as tf
    from tensorflow import keras
    from tensorflow.keras import layers
    from tensorflow.keras.applications import MobileNetV2

    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    DEFAULT_DATA_DIR = os.path.join(BASE_DIR, 'skin_data')
    MODEL_DIR = os.path.join(BASE_DIR, 'models')
    os.makedirs(MODEL_DIR, exist_ok=True)


    def parse_args():
        p = argparse.ArgumentParser(description='Train skin disease classifier with transfer learning')
        p.add_argument('--data_dir', default=DEFAULT_DATA_DIR, help='Path to dataset root (train/ val/ folders)')
        p.add_argument('--img_size', type=int, default=224)
        p.add_argument('--batch_size', type=int, default=32)
        p.add_argument('--epochs', type=int, default=20)
        p.add_argument('--lr', type=float, default=1e-4)
        p.add_argument('--fine_tune_at', type=int, default=100, help='Unfreeze layers after this index for fine-tuning')
        p.add_argument('--output', default=os.path.join(MODEL_DIR, 'skin_model.keras'))
        return p.parse_args()


    def build_model(num_classes, img_size=224, lr=1e-4):
        base = MobileNetV2(include_top=False, input_shape=(img_size, img_size, 3), weights='imagenet')
        x = base.output
        x = layers.GlobalAveragePooling2D()(x)
        x = layers.Dropout(0.4)(x)
        x = layers.Dense(256, activation='relu')(x)
        outputs = layers.Dense(num_classes, activation='softmax')(x)
        model = keras.Model(inputs=base.input, outputs=outputs)

        # compile with a low lr; we'll unfreeze later for fine-tuning
        model.compile(optimizer=keras.optimizers.Adam(lr), loss='categorical_crossentropy', metrics=['accuracy'])
        return model, base


    def compute_class_weights_from_dir(train_dir):
        # Count images per class
        counts = {}
        for cname in os.listdir(train_dir):
            cpath = os.path.join(train_dir, cname)
            if os.path.isdir(cpath):
                counts[cname] = len([f for f in os.listdir(cpath) if os.path.isfile(os.path.join(cpath, f))])
        total = sum(counts.values())
        # inverse frequency weighting
        weights = {}
        for k, v in counts.items():
            weights[k] = float(total / (v if v > 0 else 1))
        return counts, weights


    def train():
        args = parse_args()
        IMG_SIZE = (args.img_size, args.img_size)

        train_dir = os.path.join(args.data_dir, 'train')
        val_dir = os.path.join(args.data_dir, 'val')
        if not os.path.exists(train_dir):
            raise FileNotFoundError(f'Train directory not found: {train_dir}')
        if not os.path.exists(val_dir):
            raise FileNotFoundError(f'Val directory not found: {val_dir}')

        # Use keras preprocessing to build datasets
        train_ds = keras.preprocessing.image_dataset_from_directory(train_dir, image_size=IMG_SIZE, batch_size=args.batch_size, label_mode='categorical')
        val_ds = keras.preprocessing.image_dataset_from_directory(val_dir, image_size=IMG_SIZE, batch_size=args.batch_size, label_mode='categorical')

        class_names = train_ds.class_names
        num_classes = len(class_names)
        print('Detected classes:', class_names)

        # Prefetch for performance
        AUTOTUNE = tf.data.AUTOTUNE
        train_ds = train_ds.prefetch(buffer_size=AUTOTUNE)
        val_ds = val_ds.prefetch(buffer_size=AUTOTUNE)

        # Data augmentation
        data_augmentation = keras.Sequential([
            layers.RandomFlip('horizontal'),
            layers.RandomRotation(0.1),
            layers.RandomZoom(0.1),
            layers.RandomContrast(0.1)
        ])

        # Build model
        model, base = build_model(num_classes, img_size=args.img_size, lr=args.lr)

        # Attach augmentation and rescaling inside the model
        inputs = keras.Input(shape=(args.img_size, args.img_size, 3))
        x = data_augmentation(inputs)
        x = layers.Rescaling(1./255)(x)
        x = model(x)
        full_model = keras.Model(inputs, x)

        full_model.compile(optimizer=keras.optimizers.Adam(args.lr), loss='categorical_crossentropy', metrics=['accuracy'])

        # Compute class weights
        counts, name_weights = compute_class_weights_from_dir(train_dir)
        # Map class name to index
        name_to_index = {name: idx for idx, name in enumerate(class_names)}
        class_weight = {name_to_index[name]: float(weight) for name, weight in name_weights.items() if name in name_to_index}
        print('Class counts:', counts)
        print('Class weights:', class_weight)

        # Callbacks
        callbacks = []
        callbacks.append(keras.callbacks.ModelCheckpoint(args.output, monitor='val_accuracy', save_best_only=True, save_weights_only=False))
        callbacks.append(keras.callbacks.EarlyStopping(monitor='val_accuracy', patience=6, restore_best_weights=True))
        callbacks.append(keras.callbacks.ReduceLROnPlateau(monitor='val_loss', factor=0.5, patience=3))
        tb_logdir = os.path.join(MODEL_DIR, 'logs')
        callbacks.append(keras.callbacks.TensorBoard(log_dir=tb_logdir))

        # Initial training (base frozen)
        print('Starting initial training with base frozen...')
        for layer in base.layers:
            layer.trainable = False

        full_model.fit(train_ds, validation_data=val_ds, epochs=args.epochs, callbacks=callbacks, class_weight=class_weight)

        # Fine-tuning: unfreeze from `fine_tune_at`
        print('Starting fine-tuning...')
        for layer in base.layers[:args.fine_tune_at]:
            layer.trainable = False
        for layer in base.layers[args.fine_tune_at:]:
            layer.trainable = True

        full_model.compile(optimizer=keras.optimizers.Adam(args.lr/10), loss='categorical_crossentropy', metrics=['accuracy'])
        ft_epochs = max(5, args.epochs // 2)
        full_model.fit(train_ds, validation_data=val_ds, epochs=ft_epochs, callbacks=callbacks, class_weight=class_weight)

        # Save final model in Keras native format and also class map
        out_path = args.output
        print('Saving model to', out_path)
        full_model.save(out_path)
        class_map_path = os.path.join(MODEL_DIR, 'skin_classes.json')
        # save mapping name->index
        with open(class_map_path, 'w', encoding='utf-8') as f:
            json.dump({name: idx for idx, name in enumerate(class_names)}, f, indent=2)
        print('Saved class mapping to', class_map_path)


    if __name__ == '__main__':
        train()
