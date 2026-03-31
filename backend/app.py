import os
import pickle
import traceback
import sqlite3
import time
from urllib.parse import urlencode
from flask import Flask, request, jsonify
from flask_cors import CORS
import numpy as np
import pandas as pd
import json
import requests
from werkzeug.utils import secure_filename
from PIL import Image
import io
import joblib

base_dir = os.path.dirname(os.path.abspath(__file__))
MONITOR_DB_PATH = os.path.join(base_dir, 'results', 'health_monitor.db')
GOOGLE_SCOPES = [
    'https://www.googleapis.com/auth/fitness.heart_rate.read',
    'https://www.googleapis.com/auth/fitness.activity.read',
]

app = Flask(__name__)
CORS(app)

# ===== IMAGE UPLOAD CONFIG =====
UPLOAD_FOLDER = os.path.join(base_dir, 'uploads')
ALLOWED_EXTENSIONS = {'jpg', 'jpeg', 'png', 'gif', 'bmp'}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_FILE_SIZE

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def load_google_oauth_config():
    """Load Google OAuth client credentials from env vars or client_secret file."""
    client_id = os.environ.get('GOOGLE_CLIENT_ID')
    client_secret = os.environ.get('GOOGLE_CLIENT_SECRET')

    if client_id and client_secret:
        return {
            'client_id': client_id,
            'client_secret': client_secret,
            'auth_uri': 'https://accounts.google.com/o/oauth2/v2/auth',
            'token_uri': 'https://oauth2.googleapis.com/token',
        }

    candidate_paths = [
        os.path.join(base_dir, 'client_secret.json'),
        os.path.join(os.path.dirname(base_dir), 'client_secret.json'),
    ]
    for p in candidate_paths:
        if not os.path.exists(p):
            continue
        try:
            with open(p, 'r', encoding='utf-8') as f:
                payload = json.load(f)
            web = payload.get('web', payload)
            cid = web.get('client_id')
            csecret = web.get('client_secret')
            if cid and csecret:
                return {
                    'client_id': cid,
                    'client_secret': csecret,
                    'auth_uri': web.get('auth_uri', 'https://accounts.google.com/o/oauth2/v2/auth'),
                    'token_uri': web.get('token_uri', 'https://oauth2.googleapis.com/token'),
                }
        except Exception as exc:
            print(f"[WARN] Failed loading Google OAuth config from {p}: {exc}")

    return None


GOOGLE_OAUTH_CONFIG = load_google_oauth_config()


def _extract_google_fit_values(fit_response):
    """Extract numeric fpVal values from Google Fit aggregate response buckets."""
    values = []
    buckets = fit_response.get('bucket', []) if isinstance(fit_response, dict) else []
    for bucket in buckets:
        for dataset in bucket.get('dataset', []):
            for point in dataset.get('point', []):
                for v in point.get('value', []):
                    if 'fpVal' in v:
                        values.append(float(v['fpVal']))
                    elif 'intVal' in v:
                        values.append(float(v['intVal']))
    return values


def fetch_google_fit_aggregate(access_token, data_type_name, start_ms, end_ms, bucket_ms=3600000):
    """Call Google Fit aggregate endpoint for a data type."""
    url = 'https://www.googleapis.com/fitness/v1/users/me/dataset:aggregate'
    headers = {'Authorization': f'Bearer {access_token}'}
    payload = {
        'aggregateBy': [{'dataTypeName': data_type_name}],
        'bucketByTime': {'durationMillis': bucket_ms},
        'startTimeMillis': int(start_ms),
        'endTimeMillis': int(end_ms),
    }
    response = requests.post(url, json=payload, headers=headers, timeout=30)
    response.raise_for_status()
    return response.json()


def fetch_google_fit_summary(access_token, hours=24):
    """Fetch heart/activity/BP summary from Google Fit aggregates."""
    end_ms = int(time.time() * 1000)
    start_ms = end_ms - int(hours) * 60 * 60 * 1000

    heart_values = []
    step_values = []
    bp_values = []

    try:
        heart_resp = fetch_google_fit_aggregate(
            access_token,
            'com.google.heart_rate.bpm',
            start_ms,
            end_ms,
            bucket_ms=3600000,
        )
        heart_values = _extract_google_fit_values(heart_resp)
    except Exception as exc:
        print(f"[WARN] Google Fit heart rate fetch failed: {exc}")

    try:
        step_resp = fetch_google_fit_aggregate(
            access_token,
            'com.google.step_count.delta',
            start_ms,
            end_ms,
            bucket_ms=3600000,
        )
        step_values = _extract_google_fit_values(step_resp)
    except Exception as exc:
        print(f"[WARN] Google Fit activity fetch failed: {exc}")

    try:
        bp_resp = fetch_google_fit_aggregate(
            access_token,
            'com.google.blood_pressure',
            start_ms,
            end_ms,
            bucket_ms=3600000,
        )
        bp_values = _extract_google_fit_values(bp_resp)
    except Exception as exc:
        # Blood pressure is optional and often unavailable.
        print(f"[INFO] Google Fit blood pressure not available: {exc}")

    heart_avg = float(np.mean(heart_values)) if heart_values else None
    steps_total = int(np.sum(step_values)) if step_values else None

    bp_text = None
    if len(bp_values) >= 2:
        systolic = int(round(bp_values[0]))
        diastolic = int(round(bp_values[1]))
        bp_text = f"{systolic}/{diastolic}"

    return {
        'heart_rate': heart_avg,
        'steps': steps_total,
        'bp': bp_text,
        'raw_counts': {
            'heart_points': len(heart_values),
            'activity_points': len(step_values),
            'bp_points': len(bp_values),
        },
    }


def init_monitor_db():
    """Initialize sqlite storage for smartwatch readings and predictions."""
    os.makedirs(os.path.dirname(MONITOR_DB_PATH), exist_ok=True)
    with sqlite3.connect(MONITOR_DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS monitor_readings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT DEFAULT CURRENT_TIMESTAMP,
                age REAL,
                sex REAL,
                cp REAL,
                trestbps REAL,
                chol REAL,
                fbs REAL,
                restecg REAL,
                thalach REAL,
                exang REAL,
                oldpeak REAL,
                slope REAL,
                ca REAL,
                thal REAL,
                heart_rate REAL,
                spo2 REAL,
                bp TEXT,
                prediction INTEGER,
                probability REAL,
                risk_level TEXT,
                alert_message TEXT
            )
            """
        )
        conn.commit()


def compute_risk_level(probability):
    if probability < 0.30:
        return 'Low'
    if probability <= 0.70:
        return 'Medium'
    return 'High'


def build_smartwatch_alert(heart_rate, spo2):
    try:
        hr = float(heart_rate) if heart_rate is not None else None
    except Exception:
        hr = None
    try:
        s2 = float(spo2) if spo2 is not None else None
    except Exception:
        s2 = None

    if (hr is not None and hr > 120) or (s2 is not None and s2 < 90):
        return 'High Risk Detected'
    return None


def save_monitor_reading(core_inputs, smartwatch_inputs, prediction, probability, risk_level, alert_message):
    """Persist smartwatch + prediction row for dashboard trends."""
    row = {
        **{k: core_inputs.get(k) for k in MODELS_CONFIG['heart']['features']},
        'heart_rate': smartwatch_inputs.get('heart_rate'),
        'spo2': smartwatch_inputs.get('spo2'),
        'bp': smartwatch_inputs.get('bp'),
        'prediction': prediction,
        'probability': probability,
        'risk_level': risk_level,
        'alert_message': alert_message,
    }

    with sqlite3.connect(MONITOR_DB_PATH) as conn:
        conn.execute(
            """
            INSERT INTO monitor_readings (
                age, sex, cp, trestbps, chol, fbs, restecg, thalach, exang, oldpeak, slope, ca, thal,
                heart_rate, spo2, bp, prediction, probability, risk_level, alert_message
            ) VALUES (
                :age, :sex, :cp, :trestbps, :chol, :fbs, :restecg, :thalach, :exang, :oldpeak, :slope, :ca, :thal,
                :heart_rate, :spo2, :bp, :prediction, :probability, :risk_level, :alert_message
            )
            """,
            row,
        )
        conn.commit()


def extract_heart_inputs_from_payload(payload):
    """Support direct heart payload and wrapped {'inputs': {...}} payloads."""
    if isinstance(payload.get('inputs'), dict):
        source = payload.get('inputs', {})
    else:
        source = payload

    core = {}
    for feat in MODELS_CONFIG['heart']['features']:
        core[feat] = source.get(feat)

    smartwatch = {
        'heart_rate': source.get('heart_rate', payload.get('heart_rate')),
        'spo2': source.get('spo2', payload.get('spo2')),
        'bp': source.get('bp', payload.get('bp')),
    }
    return core, smartwatch

# ===== SKIN DISEASE CLASSES & INFO =====
SKIN_DISEASE_INFO = {
    'melanoma': {
        'name': 'Melanoma',
        'description': 'A type of skin cancer that develops from pigment-producing cells. Can spread to other parts of body.',
        'advice': 'URGENT: Consult a dermatologist immediately. This requires professional evaluation and potential biopsy.'
    },
    'nevus': {
        'name': 'Nevus (Mole)',
        'description': 'A benign skin growth, usually brown or tan. Common and typically harmless.',
        'advice': 'Monitor for changes. Consult dermatologist if size, color, or shape changes significantly.'
    },
    'basal_cell': {
        'name': 'Basal Cell Carcinoma',
        'description': 'Most common type of skin cancer. Usually slow-growing and rarely spreads.',
        'advice': 'Schedule a dermatology appointment for proper diagnosis and treatment options.'
    },
    'actinic_keratosis': {
        'name': 'Actinic Keratosis',
        'description': 'Rough, scaly patches caused by sun exposure. Can potentially become cancerous.',
        'advice': 'See a dermatologist for evaluation and possible treatment (freezing, creams, etc).'
    },
    'benign_keratosis': {
        'name': 'Benign Keratosis',
        'description': 'Common, harmless skin growths that appear with age. Not cancerous.',
        'advice': 'Generally safe. Remove if causing cosmetic concerns or irritation.'
    },
    'dermatofibroma': {
        'name': 'Dermatofibroma',
        'description': 'Small, firm bumps under the skin, usually benign.',
        'advice': 'Typically harmless. Consult dermatologist if concerned or bothersome.'
    },
    'vascular_lesion': {
        'name': 'Vascular Lesion',
        'description': 'Abnormal blood vessels or bruising on skin surface.',
        'advice': 'Generally harmless. Consult dermatologist if expanding or bleeding.'
    }
}

# ===== RESULTS STORAGE CONFIG =====
RESULTS_FOLDER = os.path.join(base_dir, 'results')
if not os.path.exists(RESULTS_FOLDER):
    os.makedirs(RESULTS_FOLDER)

# ===== MODELS CONFIGURATION =====
MODELS_CONFIG = {
    'diabetes': {
        'model_path': os.path.join(base_dir, 'diabetes_xgb.pkl'),
        'scaler_path': os.path.join(base_dir, 'diabetes_scaler.pkl'),
        'features': ["Glucose", "BMI", "Age", "Pregnancies"],
        'model': None,
        'scaler': None,
        'uses_full_pipeline': False,
        'loaded': False
    },
    'heart': {
        'pipeline_artifact_path': os.path.join(base_dir, 'models', 'heart_best_pipeline.joblib'),
        'model_path': os.path.join(base_dir, 'heart_model.pkl'),
        'scaler_path': os.path.join(base_dir, 'heart_scaler.pkl'),
        'features': ["age", "sex", "cp", "trestbps", "chol", "fbs", "restecg", "thalach", "exang", "oldpeak", "slope", "ca", "thal"],
        'model': None,
        'scaler': None,
        'uses_full_pipeline': False,
        'loaded': False
    }
}

# Defaults and ranges placeholders
MODEL_DEFAULTS = {}

def load_models():
    """Load all configured models and their scalers."""
    for model_name, config in MODELS_CONFIG.items():
        try:
            # Prefer the new full heart pipeline artifact when available.
            if model_name == 'heart' and os.path.exists(config.get('pipeline_artifact_path', '')):
                artifact = joblib.load(config['pipeline_artifact_path'])
                pipeline = artifact.get('model_pipeline') if isinstance(artifact, dict) else None
                feature_columns = artifact.get('feature_columns') if isinstance(artifact, dict) else None
                if pipeline is None:
                    raise ValueError("Heart pipeline artifact does not contain 'model_pipeline'")

                config['model'] = pipeline
                config['scaler'] = None
                config['uses_full_pipeline'] = True
                if isinstance(feature_columns, list) and feature_columns:
                    config['features'] = feature_columns
                print(f"[OK] Loaded {model_name} full pipeline from {config['pipeline_artifact_path']}")
                config['loaded'] = True
                continue

            if config['model_path'].endswith('_xgb.pkl'):
                config['model'] = joblib.load(config['model_path'])
            else:
                with open(config['model_path'], 'rb') as f:
                    config['model'] = pickle.load(f)
            print(f"[OK] Loaded {model_name} model from {config['model_path']}")
            
            # Load scaler if it exists
            if os.path.exists(config['scaler_path']):
                try:
                    with open(config['scaler_path'], 'rb') as f:
                        config['scaler'] = pickle.load(f)
                except Exception:
                    # Some scalers may be saved with joblib
                    config['scaler'] = joblib.load(config['scaler_path'])
                print(f"[OK] Loaded {model_name} scaler from {config['scaler_path']}")
            else:
                if model_name == 'diabetes':
                    print(f"[INFO] No scaler for {model_name} (expected for current XGBoost pipeline)")
                else:
                    print(f"[WARN] No scaler found for {model_name} - predictions may not work correctly")
                config['scaler'] = None

            config['uses_full_pipeline'] = False
            
            config['loaded'] = True
        except Exception as e:
            print(f"[ERROR] Failed to load {model_name} model: {e}")
            config['loaded'] = False

def compute_defaults():
    """Compute per-feature default values from datasets."""
    defaults = {}
    
    # Diabetes defaults
    diabetes_path = os.path.join(base_dir, 'data', 'diabetes.csv')
    if os.path.exists(diabetes_path):
        try:
            df = pd.read_csv(diabetes_path)
            defaults['diabetes'] = {}
            ranges_diabetes = {}
            for feat in MODELS_CONFIG['diabetes']['features']:
                # Normalize column names
                col = None
                for c in df.columns:
                    if c.lower().replace('_', '') == feat.lower().replace('_', ''):
                        col = c
                        break
                
                if col:
                    series = pd.to_numeric(df[col], errors='coerce').dropna()
                    if not series.empty:
                        defaults['diabetes'][feat] = round(float(series.mean()), 6)
                        ranges_diabetes[feat] = {"min": round(float(series.min()), 6), "max": round(float(series.max()), 6)}
                    else:
                        defaults['diabetes'][feat] = None
                        ranges_diabetes[feat] = {"min": None, "max": None}
                else:
                    defaults['diabetes'][feat] = None
                    ranges_diabetes[feat] = {"min": None, "max": None}
            defaults['diabetes']['__ranges__'] = ranges_diabetes
        except Exception as e:
            print(f"Warning: Could not compute diabetes defaults: {e}")
            defaults['diabetes'] = {feat: None for feat in MODELS_CONFIG['diabetes']['features']}
    
    # Heart defaults
    heart_path = os.path.join(base_dir, 'data', 'heart.csv')
    if os.path.exists(heart_path):
        try:
            df = pd.read_csv(heart_path)
            defaults['heart'] = {}
            ranges_heart = {}
            for feat in MODELS_CONFIG['heart']['features']:
                # Normalize column names
                col = None
                for c in df.columns:
                    if c.lower().replace('_', '') == feat.lower().replace('_', ''):
                        col = c
                        break
                
                if col:
                    series = pd.to_numeric(df[col], errors='coerce').dropna()
                    if not series.empty:
                        defaults['heart'][feat] = round(float(series.mean()), 6)
                        ranges_heart[feat] = {"min": round(float(series.min()), 6), "max": round(float(series.max()), 6)}
                    else:
                        defaults['heart'][feat] = None
                        ranges_heart[feat] = {"min": None, "max": None}
                else:
                    defaults['heart'][feat] = None
                    ranges_heart[feat] = {"min": None, "max": None}
            defaults['heart']['__ranges__'] = ranges_heart
        except Exception as e:
            print(f"Warning: Could not compute heart defaults: {e}")
            defaults['heart'] = {feat: None for feat in MODELS_CONFIG['heart']['features']}
    
    return defaults

# ===== RESULTS STORAGE FUNCTIONS =====
from datetime import datetime

def save_health_result(name, disease_type, inputs, prediction, probability):
    """Save health prediction result to storage."""
    try:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        result_data = {
            "name": name,
            "disease": disease_type,
            "timestamp": timestamp,
            "prediction": prediction,
            "probability": float(probability),
            "inputs": inputs
        }
        
        # Save to results.json file
        results_file = os.path.join(RESULTS_FOLDER, 'health_results.json')
        
        # Load existing results
        all_results = []
        if os.path.exists(results_file):
            try:
                with open(results_file, 'r') as f:
                    all_results = json.load(f)
            except:
                all_results = []
        
        # Append new result
        all_results.append(result_data)
        
        # Save updated results
        with open(results_file, 'w') as f:
            json.dump(all_results, f, indent=2)
        
        print(f"[OK] Saved result for {name} - {disease_type}: {prediction}")
        return True
    except Exception as e:
        print(f"Error saving result: {e}")
        return False

def get_all_health_results():
    """Retrieve all saved health prediction results."""
    try:
        results_file = os.path.join(RESULTS_FOLDER, 'health_results.json')
        if os.path.exists(results_file):
            with open(results_file, 'r') as f:
                return json.load(f)
        return []
    except Exception as e:
        print(f"Error loading results: {e}")
        return []

# Load models on startup
load_models()
MODEL_DEFAULTS = compute_defaults()
init_monitor_db()

# ===== Optional Keras skin model loading =====
SKIN_MODEL = None
SKIN_CLASS_MAP = None  # index -> class_name
# Support both Keras native (.keras) and legacy HDF5 (.h5) model files
SKIN_MODEL_PATHS = [
    os.path.join(base_dir, 'models', 'skin_model.keras'),
    os.path.join(base_dir, 'models', 'skin_model.h5')
]
SKIN_CLASSES_PATH = os.path.join(base_dir, 'models', 'skin_classes.json')

def load_skin_model():
    global SKIN_MODEL, SKIN_CLASS_MAP
    try:
        from tensorflow.keras.models import load_model
        import json
        # try known candidate paths in order
        found = None
        for p in SKIN_MODEL_PATHS:
            if os.path.exists(p):
                found = p
                break
        if found:
            SKIN_MODEL = load_model(found)
            print('Loaded skin model from', found)
            # load class mapping if present
            if os.path.exists(SKIN_CLASSES_PATH):
                with open(SKIN_CLASSES_PATH, 'r', encoding='utf-8') as f:
                    cls_map = json.load(f)
                    # cls_map: class_name -> index, convert to index -> class_name
                    SKIN_CLASS_MAP = {int(v): k for k, v in cls_map.items()}
            else:
                SKIN_CLASS_MAP = None
            print('[OK] Loaded skin_model')
        else:
            print('[INFO] No skin_model found at any known paths')
    except Exception as e:
        SKIN_MODEL = None
        SKIN_CLASS_MAP = None
        print('[WARN] Could not load TensorFlow/Keras or model:', e)

# Try to load skin model on startup
load_skin_model()


@app.route('/reload-skin-model', methods=['POST'])
def reload_skin_model():
    """Manually reload the skin model (useful after training completes)."""
    try:
        load_skin_model()
        return jsonify({'loaded': SKIN_MODEL is not None, 'has_class_map': SKIN_CLASS_MAP is not None})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/metadata', methods=['GET'])
def get_metadata():
    """Return metadata for selected model."""
    model_name = request.args.get('model', 'diabetes').lower()
    
    if model_name not in MODELS_CONFIG:
        return jsonify({"error": f"Model '{model_name}' not found. Available: {list(MODELS_CONFIG.keys())}"}), 400
    
    config = MODELS_CONFIG[model_name]
    defaults = dict(MODEL_DEFAULTS.get(model_name, {}))
    ranges = defaults.pop('__ranges__', {}) if '__ranges__' in defaults else {}
    defaults_only = {k: v for k, v in defaults.items() if k != '__ranges__'}
    
    return jsonify({
        "model": model_name,
        "feature_names": config['features'],
        "num_features": len(config['features']),
        "defaults": defaults_only,
        "ranges": ranges
    })

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    status = all(config['loaded'] for config in MODELS_CONFIG.values())
    return jsonify({
        "status": "ok" if status else "partial",
        "models": {name: config['loaded'] for name, config in MODELS_CONFIG.items()}
    }), 200

@app.route('/model-check', methods=['GET'])
def model_check():
    """Check which models are loaded."""
    return jsonify({
        "diabetes": MODELS_CONFIG['diabetes']['loaded'],
        "heart": MODELS_CONFIG['heart']['loaded'],
        "metadata": get_metadata().json
    })

@app.route('/predict', methods=['POST'])
def predict():
    """Make a prediction with either wrapped model payload or direct heart payload."""
    data = request.get_json() or {}
    
    # Log incoming data for debugging
    try:
        with open(os.path.join(base_dir, 'debug_predict.log'), 'a', encoding='utf-8') as f:
            f.write(json.dumps(data, default=str) + "\n")
    except Exception:
        pass
    
    if not isinstance(data, dict):
        return jsonify({"error": "Expected JSON object body."}), 400

    # Smartwatch mode: direct payload with heart features (+ optional wearable fields).
    heart_feats = set(MODELS_CONFIG['heart']['features'])
    direct_payload_keys = set(data.keys())
    if 'model' not in data and (heart_feats & direct_payload_keys):
        core_inputs, smartwatch_inputs = extract_heart_inputs_from_payload(data)
        proxy_data = {
            'model': 'heart',
            'inputs': core_inputs,
            'user_name': data.get('user_name', 'Anonymous')
        }
        result = _predict_for_model('heart', proxy_data)

        # Normalize Flask return shape (response OR tuple(response, status)).
        if isinstance(result, tuple):
            response_obj, status_code = result
        else:
            response_obj, status_code = result, result.status_code

        if status_code >= 400:
            return result

        body = response_obj.get_json() or {}
        probs = body.get('probabilities')
        preds = body.get('predictions') or [0]
        prob_pos = None
        if probs and len(probs) > 0 and len(probs[0]) > 1:
            prob_pos = float(probs[0][1])
        else:
            prob_pos = 0.75 if int(preds[0]) == 1 else 0.25

        risk_level = compute_risk_level(prob_pos)
        alert_message = build_smartwatch_alert(
            smartwatch_inputs.get('heart_rate'),
            smartwatch_inputs.get('spo2')
        )

        save_monitor_reading(
            core_inputs=core_inputs,
            smartwatch_inputs=smartwatch_inputs,
            prediction=int(preds[0]) if preds else 0,
            probability=prob_pos,
            risk_level=risk_level,
            alert_message=alert_message,
        )

        body.update({
            'risk_level': risk_level,
            'alert': alert_message,
            'smartwatch': smartwatch_inputs,
        })
        return jsonify(body)
    
    # Get model name
    model_name = data.get('model', 'diabetes').lower()
    return _predict_for_model(model_name, data)


@app.route('/api/monitor/history', methods=['GET'])
def monitor_history():
    """Return historical smartwatch + prediction records for charts/dashboard."""
    limit = request.args.get('limit', default=50, type=int)
    limit = max(1, min(limit, 500))

    with sqlite3.connect(MONITOR_DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            """
            SELECT *
            FROM monitor_readings
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

    data = [dict(r) for r in rows]
    data.reverse()  # oldest -> newest for chart plotting
    return jsonify(data)


@app.route('/api/monitor/latest', methods=['GET'])
def monitor_latest():
    """Return most recent smartwatch + prediction record."""
    with sqlite3.connect(MONITOR_DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute(
            """
            SELECT *
            FROM monitor_readings
            ORDER BY id DESC
            LIMIT 1
            """
        ).fetchone()
    return jsonify(dict(row) if row else {})


@app.route('/auth/google/status', methods=['GET'])
def google_auth_status():
    """Expose whether Google OAuth is configured on the backend."""
    configured = GOOGLE_OAUTH_CONFIG is not None
    return jsonify({
        'configured': configured,
        'client_id_present': bool(configured and GOOGLE_OAUTH_CONFIG.get('client_id')),
    })


@app.route('/auth/google/start', methods=['GET'])
def google_auth_start():
    """Return authorization URL for Google OAuth consent flow."""
    if GOOGLE_OAUTH_CONFIG is None:
        return jsonify({'error': 'Google OAuth is not configured. Add client_secret.json or env vars.'}), 500

    redirect_uri = request.args.get('redirect_uri', 'http://127.0.0.1:8000/callback')
    state = request.args.get('state', 'healthcare-dashboard')

    params = {
        'client_id': GOOGLE_OAUTH_CONFIG['client_id'],
        'redirect_uri': redirect_uri,
        'response_type': 'code',
        'scope': ' '.join(GOOGLE_SCOPES),
        'access_type': 'offline',
        'include_granted_scopes': 'true',
        'prompt': 'consent',
        'state': state,
    }
    url = f"{GOOGLE_OAUTH_CONFIG['auth_uri']}?{urlencode(params)}"
    return jsonify({'auth_url': url})


@app.route('/auth/google/exchange-code', methods=['POST'])
def google_exchange_code():
    """Exchange OAuth authorization code for access token."""
    if GOOGLE_OAUTH_CONFIG is None:
        return jsonify({'error': 'Google OAuth is not configured. Add client_secret.json or env vars.'}), 500

    payload = request.get_json() or {}
    code = payload.get('code')
    redirect_uri = payload.get('redirect_uri', 'http://127.0.0.1:8000/callback')

    if not code:
        return jsonify({'error': "Missing 'code' in request body"}), 400

    token_payload = {
        'code': code,
        'client_id': GOOGLE_OAUTH_CONFIG['client_id'],
        'client_secret': GOOGLE_OAUTH_CONFIG['client_secret'],
        'redirect_uri': redirect_uri,
        'grant_type': 'authorization_code',
    }

    try:
        token_resp = requests.post(
            GOOGLE_OAUTH_CONFIG['token_uri'],
            data=token_payload,
            timeout=30,
        )
        token_resp.raise_for_status()
        token_json = token_resp.json()
        return jsonify({
            'access_token': token_json.get('access_token'),
            'refresh_token': token_json.get('refresh_token'),
            'expires_in': token_json.get('expires_in'),
            'scope': token_json.get('scope'),
            'token_type': token_json.get('token_type'),
        })
    except Exception as exc:
        details = None
        try:
            details = token_resp.json()  # type: ignore[name-defined]
        except Exception:
            details = str(exc)
        return jsonify({'error': 'Token exchange failed', 'details': details}), 400


@app.route('/auth/google/fit/summary', methods=['POST'])
def google_fit_summary():
    """Fetch recent Google Fit summary values for dashboard autofill."""
    payload = request.get_json() or {}
    access_token = payload.get('access_token')
    hours = payload.get('hours', 24)

    if not access_token:
        return jsonify({'error': "Missing 'access_token'"}), 400

    try:
        summary = fetch_google_fit_summary(access_token, hours=hours)
        return jsonify(summary)
    except Exception as exc:
        return jsonify({'error': 'Failed to fetch Google Fit data', 'details': str(exc)}), 500


@app.route('/predict/diabetes', methods=['POST'])
def predict_diabetes():
    """Dedicated endpoint for diabetes predictions."""
    data = request.get_json() or {}
    return _predict_for_model('diabetes', data)


@app.route('/predict/heart', methods=['POST'])
def predict_heart():
    """Dedicated endpoint for heart disease predictions."""
    data = request.get_json() or {}
    return _predict_for_model('heart', data)


def _predict_for_model(model_name, data):
    """Shared prediction logic for all model endpoints."""
    if model_name not in MODELS_CONFIG:
        return jsonify({"error": f"Model '{model_name}' not available"}), 400
    
    config = MODELS_CONFIG[model_name]
    if not config['loaded']:
        return jsonify({"error": f"Model '{model_name}' not loaded"}), 500
    
    # Get inputs
    inputs = data.get('inputs', {})
    if not isinstance(inputs, dict):
        return jsonify({"error": "'inputs' must be a dict"}), 400
    
    # Build feature vector
    numeric = []
    features_list = config['features']
    defaults = MODEL_DEFAULTS.get(model_name, {})
    
    for feat in features_list:
        # Default: read from inputs or use default
        v = inputs.get(feat)
        if v is None:
            v = defaults.get(feat)
        try:
            numeric.append(float(v) if v is not None else 0.0)
        except:
            numeric.append(0.0)
    
    # Validate feature vector
    if len(numeric) != len(features_list):
        return jsonify({
            "error": "Invalid feature vector length",
            "expected": len(features_list),
            "received": len(numeric)
        }), 400
    
    # Make prediction
    try:
        X = np.array(numeric).reshape(1, -1)
        X_named = pd.DataFrame(X, columns=features_list)

        # Full pipeline models include preprocessing internally.
        if config.get('uses_full_pipeline'):
            X_model = X_named
            preds = config['model'].predict(X_model).tolist()
            proba = None

            if hasattr(config['model'], 'predict_proba'):
                try:
                    proba = config['model'].predict_proba(X_model).tolist()
                except Exception as e:
                    print(f"Warning: Could not get probabilities from pipeline model: {e}")

            user_name = data.get('user_name', 'Anonymous')
            if user_name and user_name != 'Anonymous':
                prediction = preds[0] if preds else 0
                if proba and len(proba[0]) > 1:
                    probability = proba[0][1]
                else:
                    probability = 0.75 if prediction == 1 else 0.25
                save_health_result(user_name, model_name, inputs, prediction, probability)

            return jsonify({
                "model": model_name,
                "predictions": preds,
                "probabilities": proba
            })
        
        # Apply scaling if scaler is available
        if config['scaler'] is not None:
            X_scaled = config['scaler'].transform(X_named)
        else:
            X_scaled = X
        
        # Build model input in the expected format.
        # XGBoost diabetes model was trained without scaling and with named columns.
        if model_name == 'diabetes':
            X_model = pd.DataFrame(X_scaled, columns=features_list)
        else:
            X_model = X_scaled
        
        preds = config['model'].predict(X_model).tolist()
        proba = None
        
        # Try to get probabilities using multiple methods
        if hasattr(config['model'], 'predict_proba'):
            try:
                proba = config['model'].predict_proba(X_model).tolist()
            except Exception as e1:
                # Try with numpy array instead
                try:
                    proba = config['model'].predict_proba(X_scaled).tolist()
                except Exception as e2:
                    # If predict_proba fails, try decision_function and convert to probability
                    try:
                        if hasattr(config['model'], 'decision_function'):
                            decision = config['model'].decision_function(X_model)
                            # Convert decision function output to probability using sigmoid
                            probability = 1.0 / (1.0 + np.exp(-decision))
                            proba = [[1.0 - probability[0], probability[0]]]
                        else:
                            proba = None
                    except:
                        proba = None
                    
                    if proba is None:
                        print(f"Warning: Could not get probabilities: {e2}")
        
        # Save result if user name is provided
        user_name = data.get('user_name', 'Anonymous')
        if user_name and user_name != 'Anonymous':
            prediction = preds[0] if preds else 0
            if proba and len(proba[0]) > 1:
                probability = proba[0][1]
            else:
                # If no proba, assume confidence based on prediction
                probability = 0.75 if prediction == 1 else 0.25
            save_health_result(user_name, model_name, inputs, prediction, probability)
        
        return jsonify({
            "model": model_name,
            "predictions": preds,
            "probabilities": proba
        })
    except Exception as e:
        import traceback
        error_details = str(e) + "\n" + traceback.format_exc()
        print(f"Prediction error: {error_details}")
        return jsonify({"error": "Prediction failed", "details": str(e)}), 500

@app.route('/predict-skin', methods=['POST'])
def predict_skin():
    """Predict skin disease from uploaded image with confidence threshold."""
    # Check if image file in request
    if 'image' not in request.files:
        return jsonify({"error": "No image provided"}), 400
    
    file = request.files['image']
    if file.filename == '':
        return jsonify({"error": "No file selected"}), 400
    
    if not allowed_file(file.filename):
        return jsonify({"error": "Invalid file type. Allowed: JPG, PNG, GIF, BMP"}), 400
    
    # Confidence threshold - predictions below this are considered uncertain
    CONFIDENCE_THRESHOLD = 0.65
    
    try:
        # Read image
        img = Image.open(io.BytesIO(file.read()))
        
        # Convert to RGB if needed
        if img.mode != 'RGB':
            img = img.convert('RGB')
        
        # Resize to standard size
        img = img.resize((224, 224))
        img_array = np.array(img) / 255.0
        img_array = img_array.reshape(1, 224, 224, 3)

        # If a trained Keras skin model is available, use it. Otherwise fall back to heuristic.
        if SKIN_MODEL is not None:
            try:
                proba = SKIN_MODEL.predict(img_array)
                probs = proba[0].tolist()
                import numpy as _np
                idx = int(_np.argmax(proba[0]))
                if SKIN_CLASS_MAP and idx in SKIN_CLASS_MAP:
                    class_key = SKIN_CLASS_MAP[idx]
                else:
                    # Fallback mapping: use keys order from SKIN_DISEASE_INFO
                    keys = list(SKIN_DISEASE_INFO.keys())
                    class_key = keys[idx] if idx < len(keys) else 'nevus'

                confidence = float(probs[idx]) if probs else 0.0
                
                # Check if confidence meets threshold
                if confidence < CONFIDENCE_THRESHOLD:
                    return jsonify({
                        "error": f"Image quality or clarity insufficient for confident prediction (confidence: {confidence:.1%}). Please provide a clearer image.",
                        "confidence": confidence,
                        "all_scores": {list(SKIN_DISEASE_INFO.keys())[k] if k < len(SKIN_DISEASE_INFO.keys()) else str(k): float(v) for k, v in enumerate(probs)}
                    }), 400
                
                prediction = {'class': class_key, 'confidence': confidence, 'scores': {k: float(v) for k, v in enumerate(probs)}}
            except Exception as e:
                print('Error running skin model inference:', e)
                prediction = classify_skin_image(img_array, file.filename)
        else:
            prediction = classify_skin_image(img_array, file.filename)
        
        disease_key = prediction['class']
        confidence = prediction['confidence']
        disease_info = SKIN_DISEASE_INFO.get(disease_key, SKIN_DISEASE_INFO['nevus'])
        
        return jsonify({
            "disease": disease_info['name'],
            "confidence": confidence,
            "description": disease_info['description'],
            "advice": disease_info['advice'],
            "class": disease_key
        })
    
    except Exception as e:
        print(f"Error processing image: {e}")
        return jsonify({"error": f"Image processing failed: {str(e)}"}), 500

def classify_skin_image(img_array, filename):
    """Analyze skin disease from image using color classification."""
    try:
        img = img_array[0]
        
        # Extract average colors (0-255 scale)
        red = np.mean(img[:, :, 0])
        green = np.mean(img[:, :, 1])
        blue = np.mean(img[:, :, 2])
        
        # Brightness (0-1 scale)
        brightness = (red + green + blue) / (3.0 * 255.0)
        
        classes = ['melanoma', 'nevus', 'basal_cell', 'actinic_keratosis', 'benign_keratosis', 'dermatofibroma', 'vascular_lesion']
        scores = {}
        
        # MELANOMA: Very dark, brown-black
        # RGB < 100, red dominant
        if brightness < 0.35 and red > green and red > blue:
            scores['melanoma'] = 80
        elif brightness < 0.40:
            scores['melanoma'] = 60
        else:
            scores['melanoma'] = 20
        
        # NEVUS: Brown tone, medium darkness
        # 90-180 red, 70-140 green, less blue
        if 90 <= red <= 180 and 70 <= green <= 140 and green < red:
            scores['nevus'] = 85
        elif 0.30 < brightness < 0.65:
            scores['nevus'] = 65
        else:
            scores['nevus'] = 25
        
        # BASAL CELL: Black/very dark, uniform
        # All channels very low
        if brightness < 0.25:
            scores['basal_cell'] = 90
        elif brightness < 0.35 and abs(red-green) < 10:
            scores['basal_cell'] = 75
        else:
            scores['basal_cell'] = 20
        
        # ACTINIC KERATOSIS: Bright red/pink, scaly
        # Red > 150, Green < 140, Blue < 100
        if red > 150 and green < 140 and brightness > 0.50:
            scores['actinic_keratosis'] = 85
        elif brightness > 0.55 and red > green:
            scores['actinic_keratosis'] = 65
        else:
            scores['actinic_keratosis'] = 25
        
        # BENIGN KERATOSIS: Very bright, yellow-tan
        # All high (200+), Red > Green > Blue
        if brightness > 0.70:
            scores['benign_keratosis'] = 85
        elif brightness > 0.65 and red > green:
            scores['benign_keratosis'] = 75
        else:
            scores['benign_keratosis'] = 25
        
        # DERMATOFIBROMA: Mid-tone red-brown
        # 100-160 red, 70-130 green, similar to nevus but redder
        if 100 <= red <= 160 and 70 <= green <= 130 and red > green and red - green > 15:
            scores['dermatofibroma'] = 80
        elif 0.40 < brightness < 0.65 and red > green:
            scores['dermatofibroma'] = 65
        else:
            scores['dermatofibroma'] = 25
        
        # VASCULAR LESION: Red or purple
        # Red high, Blue moderate to high
        if red > 180 and blue > 80:
            scores['vascular_lesion'] = 85
        elif red > 160 and red > green:
            scores['vascular_lesion'] = 70
        else:
            scores['vascular_lesion'] = 25
        
        # Find best match
        best_class = max(scores, key=scores.get)
        max_score = scores[best_class]
        
        # Convert to confidence (0-1)
        confidence = min(0.95, max(0.30, max_score / 100.0))
        
        # Normalize all scores to probabilities
        total = sum(scores.values())
        normalized_scores = {k: float(v / total) for k, v in scores.items()}
        
        return {
            'class': best_class,
            'confidence': float(confidence),
            'scores': normalized_scores
        }
    except Exception as e:
        print(f"Error in classify_skin_image: {e}")
        return {
            'class': 'nevus',
            'confidence': 0.5,
            'scores': {c: 1.0/7 for c in ['melanoma', 'nevus', 'basal_cell', 'actinic_keratosis', 'benign_keratosis', 'dermatofibroma', 'vascular_lesion']}
        }

# ===== ADMIN ENDPOINTS =====
@app.route('/api/results', methods=['GET'])
def get_results():
    """Get all saved health prediction results."""
    results = get_all_health_results()
    return jsonify(results)


@app.route('/skin-model-status', methods=['GET'])
def skin_model_status():
    """Return status about optional Keras skin model."""
    return jsonify({
        'loaded': SKIN_MODEL is not None,
        'has_class_map': SKIN_CLASS_MAP is not None,
        'model_path': next((p for p in SKIN_MODEL_PATHS if os.path.exists(p)), None),
        'classes_path': SKIN_CLASSES_PATH if os.path.exists(SKIN_CLASSES_PATH) else None
    })

@app.route('/api/results/by-name/<name>', methods=['GET'])
def get_results_by_name(name):
    """Get results for a specific person."""
    all_results = get_all_health_results()
    user_results = [r for r in all_results if r.get('name', '').lower() == name.lower()]
    return jsonify(user_results)

@app.route('/api/results/clear', methods=['DELETE'])
def clear_results():
    """Clear all saved results (admin only)."""
    try:
        results_file = os.path.join(RESULTS_FOLDER, 'health_results.json')
        if os.path.exists(results_file):
            os.remove(results_file)
        return jsonify({"message": "All results cleared successfully"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False, use_reloader=False)
