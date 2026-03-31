import urllib.request
import json

url = 'http://127.0.0.1:5000/predict'
payload = {
    'model': 'diabetes',
    'inputs': {
        'Glucose': 189,
        'BMI': 37.3,
        'Age': 52,
        'Pregnancies': 7
    },
    'user_name': 'TestHighRisk'
}

data = json.dumps(payload).encode('utf-8')
req = urllib.request.Request(url, data=data, headers={'Content-Type': 'application/json'})
with urllib.request.urlopen(req, timeout=5) as resp:
    result = json.loads(resp.read().decode('utf-8'))
    print(json.dumps(result, indent=2))
