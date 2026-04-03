import requests

print('=== TESTING DIFFERENT HEART VS DIABETES RISKS ===\n')

tests = [
    ('Young healthy', {'age':30,'sex':0,'bmi':22,'glucose':90,'blood_pressure':110}),
    ('Glucose focus', {'age':40,'sex':1,'bmi':24,'glucose':180,'blood_pressure':115}),
    ('Heart focus', {'age':60,'sex':1,'bmi':26,'glucose':105,'blood_pressure':160,'smoking':'yes'}),
    ('Both risks', {'age':65,'sex':1,'bmi':31,'glucose':160,'blood_pressure':150,'smoking':'yes'}),
]

for label, data in tests:
    r = requests.post('http://127.0.0.1:5000/api/health-risk', json=data)
    risks = r.json()['risks']
    h = int(risks['heart_risk']*100)
    d = int(risks['diabetes_risk']*100)
    diff = abs(h - d)
    print(f'{label:20s} | Heart:{h:3d}%  Diabetes:{d:3d}%  Diff:{diff:3d}%')
