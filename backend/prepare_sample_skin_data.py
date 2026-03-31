import os
import io
import random
from PIL import Image, ImageEnhance
import requests

BASE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE, 'skin_data')
TRAIN_DIR = os.path.join(DATA_DIR, 'train')
VAL_DIR = os.path.join(DATA_DIR, 'val')

CLASSES = ['melanoma','nevus','basal_cell','actinic_keratosis','benign_keratosis','dermatofibroma','vascular_lesion']

SAMPLE_URLS = [
    'https://picsum.photos/800/600',
    'https://upload.wikimedia.org/wikipedia/commons/8/8c/Cranberry_%28fruit%29.jpg',
    'https://storage.googleapis.com/download.tensorflow.org/example_images/592px-Red_sunflower.jpg'
]

os.makedirs(TRAIN_DIR, exist_ok=True)
os.makedirs(VAL_DIR, exist_ok=True)
for c in CLASSES:
    os.makedirs(os.path.join(TRAIN_DIR, c), exist_ok=True)
    os.makedirs(os.path.join(VAL_DIR, c), exist_ok=True)

print('Downloading sample image (trying multiple URLs)...')
r = None
for url in SAMPLE_URLS:
    try:
        print('Trying', url)
        r = requests.get(url, timeout=30)
        im = Image.open(io.BytesIO(r.content)).convert('RGB')
        print('Downloaded from', url)
        break
    except Exception as e:
        print('Failed to download/parse from', url, '-', e)

if r is None:
    raise RuntimeError('Could not download any sample image')

# Generate images

def augment_and_save(base_img, out_path, count=20):
    for i in range(count):
        img = base_img.copy()
        # random crop
        w, h = img.size
        cw, ch = int(w*0.9), int(h*0.9)
        left = random.randint(0, w-cw)
        top = random.randint(0, h-ch)
        img = img.crop((left, top, left+cw, top+ch))
        img = img.resize((224,224))
        # color jitter
        enh = ImageEnhance.Color(img)
        img = enh.enhance(random.uniform(0.7,1.3))
        enh = ImageEnhance.Brightness(img)
        img = enh.enhance(random.uniform(0.8,1.2))
        # rotate
        img = img.rotate(random.uniform(-25,25))
        fname = os.path.join(out_path, f'sample_{i}.jpg')
        img.save(fname, quality=85)

# Create 30 train and 8 val images per class
for c in CLASSES:
    print('Preparing class', c)
    augment_and_save(im, os.path.join(TRAIN_DIR, c), count=30)
    augment_and_save(im, os.path.join(VAL_DIR, c), count=8)

print('Sample dataset prepared at', DATA_DIR)
print('Train folders:')
for c in CLASSES:
    print(' -', c, len(os.listdir(os.path.join(TRAIN_DIR, c))))
print('Val folders:')
for c in CLASSES:
    print(' -', c, len(os.listdir(os.path.join(VAL_DIR, c))))
