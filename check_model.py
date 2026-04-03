import joblib

model = joblib.load(r'C:\Users\Anas Inamdar\healthcare-ai-pathway-main\backend\models\heart_best_pipeline.joblib')
print('Type:', type(model))
print()
if isinstance(model, dict):
    print('Dict with keys:')
    for k in model.keys():
        print(f'  {k}: {type(model[k]).__name__}')
    if 'model' in model:
        print('\nModel object type:', type(model['model']))
        print('Has predict_proba:', hasattr(model['model'], 'predict_proba'))
else:
    print('Has predict_proba:', hasattr(model, 'predict_proba'))
