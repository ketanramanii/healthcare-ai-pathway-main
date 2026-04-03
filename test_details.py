#!/usr/bin/env python3
import requests
import json

payload = {
    'user_id': 'test_debug',
    'age': 35,
    'sex': 0,
    'gender': 'female',
    'bmi': 24,
    'bp': '120/80',
    'glucose': 95,
    'smoking': 'no'
}

r = requests.post('http://127.0.0.1:5000/api/health-risk', json=payload)
print(f'Status: {r.status_code}')
print(f'Response:\n{r.text}')
