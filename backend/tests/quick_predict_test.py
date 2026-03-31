import os
import time
import requests

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
img_path = os.path.join(BASE, 'skin_data', 'train', 'melanoma', 'sample_0.jpg')
url = 'http://127.0.0.1:5000/predict-skin'

for i in range(12):
    try:
        if not os.path.exists(img_path):
            print('Test image not found at', img_path)
            break
        with open(img_path, 'rb') as f:
            files = {'image': f}
            r = requests.post(url, files=files, timeout=10)
            print('Status:', r.status_code)
            try:
                print(r.json())
            except Exception:
                print(r.text)
            break
    except Exception as e:
        print('Attempt', i+1, 'failed:', e)
        time.sleep(1)
else:
    print('Server did not respond after retries')
