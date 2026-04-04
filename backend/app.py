import os
import pickle
import traceback
import sqlite3
import time
import uuid
from urllib.parse import urlencode
from flask import Flask, request, jsonify, send_from_directory, send_file
from flask_cors import CORS
import numpy as np
import pandas as pd
import json
import requests
from werkzeug.utils import secure_filename
import joblib

# === Import new health risk engine ===

from health_risk_engine.engine import calculate_health_risk
from health_risk_engine.explanation import explain_risk, generate_advanced_insights
from health_risk_engine.report_storage import get_report_storage
from health_risk_engine.pdf_generator import get_pdf_generator
from health_risk_engine.pdf_parser import get_pdf_parser

app = Flask(__name__, static_folder='../template', static_url_path='/template')
# Configure CORS - allow all origins for local development
CORS(app, 
     origins=["*"],
     allow_headers=["Content-Type", "Authorization"],
     methods=["GET", "POST", "OPTIONS"],
     supports_credentials=False)

# ===== BASE CONFIG =====
base_dir = os.path.dirname(os.path.abspath(__file__))

# File upload configuration
UPLOAD_FOLDER = os.path.join(base_dir, 'uploads')
ALLOWED_EXTENSIONS = {'pdf', 'txt'}
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_FILE_SIZE


def allowed_file(filename):
    """Check if file extension is allowed."""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# === Dashboard Routes ===
@app.route('/dashboard')
def dashboard():
    """Serve the unified health dashboard from the backend."""
    template_dir = os.path.join(base_dir, '..', 'template')
    return send_from_directory(template_dir, 'unified-health-dashboard.html')


# === File Upload & Parsing API ===
@app.route('/api/parse-report', methods=['POST', 'OPTIONS'])
def api_parse_report():
    """
    Upload and parse medical report to extract health metrics.
    Supports PDF and text files.
    """
    print(f"[DEBUG] api_parse_report called: method={request.method}")
    
    if request.method == 'OPTIONS':
        print("[DEBUG] Handling OPTIONS request")
        return '', 200
    
    print(f"[DEBUG] Processing POST request")
    print(f"[DEBUG] request.files keys: {list(request.files.keys())}")
    
    try:
        # Check for file in request
        if 'file' not in request.files:
            print("[DEBUG] No 'file' in request.files")
            return jsonify({"error": "No file provided"}), 400
        
        file = request.files['file']
        print(f"[DEBUG] File received: {file.filename}")
        
        if file.filename == '':
            print("[DEBUG] Empty filename")
            return jsonify({"error": "No file selected"}), 400
        
        if not allowed_file(file.filename):
            print(f"[DEBUG] File not allowed: {file.filename}")
            return jsonify({"error": f"File type not allowed. Allowed: {', '.join(ALLOWED_EXTENSIONS)}"}), 400
        
        # Save file temporarily
        filename = secure_filename(file.filename)
        timestamp = str(int(time.time()))
        filename = f"{timestamp}_{filename}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        print(f"[DEBUG] Saving file to: {filepath}")
        file.save(filepath)
        
        try:
            # Parse the file based on extension
            parser = get_pdf_parser()
            print(f"[DEBUG] Parser initialized")
            
            if filename.lower().endswith('.pdf'):
                metrics = parser.extract_from_pdf(filepath)
            else:
                # Text file - read and extract
                with open(filepath, 'r', encoding='utf-8') as f:
                    text = f.read()
                metrics = parser.extract_metrics(text)
            
            print(f"[DEBUG] Extracted metrics: {list(metrics.keys())}")
            
            # Safely remove the temporary file
            try:
                os.remove(filepath)
            except:
                pass
            
            # Check for errors in parsing
            if 'error' in metrics:
                print(f"[DEBUG] Error in metrics: {metrics['error']}")
                return jsonify(metrics), 400
            
            result = {
                "success": True,
                "metrics": metrics,
                "message": f"Successfully extracted {len(metrics)} metrics from report"
            }
            print(f"[DEBUG] Returning success: {result['message']}")
            return jsonify(result)
        
        except Exception as parse_err:
            # Clean up file on error
            try:
                os.remove(filepath)
            except:
                pass
            
            error_msg = f"Error parsing report: {str(parse_err)}"
            print(f"[ERROR] {error_msg}")
            traceback.print_exc()
            return jsonify({"error": error_msg}), 500
    
    except Exception as e:
        error_msg = f"Error processing upload: {str(e)}"
        print(f"[ERROR] {error_msg}")
        traceback.print_exc()
        return jsonify({"error": error_msg}), 500


# === Unified Health Risk API ===
@app.route('/api/health-risk', methods=['OPTIONS'])
def api_health_risk_options():
    """Handle CORS preflight request."""
    return '', 200

@app.route('/api/health-risk', methods=['POST', 'GET'])
def api_health_risk():
    """Unified endpoint: runs all models, aggregates risk, and provides explanations."""
    try:
        if request.method == 'GET':
            return jsonify({"message": "API is running! Use POST to get risk assessment results."})
        
        user_data = request.get_json() or {}
        # Defensive: only allow dict
        if not isinstance(user_data, dict):
            return jsonify({"error": "Expected JSON object body."}), 400
        
        print(f"[DEBUG] Received user data: {user_data}")
        
        # Run risk calculation
        risk_results = calculate_health_risk(user_data)
        print(f"[DEBUG] Risk results: {risk_results}")
        
        explanations = explain_risk(risk_results, user_data)
        print(f"[DEBUG] Explanations: {explanations}")

        risk_score = compute_risk_score(risk_results)
        recommendations = build_recommendations(risk_results)

        user_id = user_data.get('user_id') or user_data.get('session_id')
        comparison = None
        message = None
        insights = []
        previous_report = None
        
        if user_id:
            storage = get_report_storage()
            previous_report = storage.get_last_report(user_id)
            comparison = compare_with_previous(previous_report, user_data, risk_score)
            
            # Generate advanced insights
            insights = generate_advanced_insights(risk_results, user_data, previous_report)
            
            if comparison is None:
                message = "This is your first report. Future reports will show trends and improvements."
            else:
                message = "Comparing with your previous assessment..."
        else:
            message = "Health tracking started. Future reports will show trends."
            insights = generate_advanced_insights(risk_results, user_data, None)
        
        return jsonify({
            "risks": risk_results,
            "risk_score": risk_score,
            "explanations": explanations,
            "recommendations": recommendations,
            "comparison": comparison,
            "message": message,
            "insights": insights
        })
    except Exception as e:
        error_msg = f"Error calculating health risk: {str(e)}"
        print(f"[ERROR] {error_msg}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": error_msg}), 500


# === Report Management APIs ===
@app.route('/api/save-report', methods=['POST'])
def api_save_report():
    """Save a health risk assessment report to the database."""
    try:
        data = request.get_json() or {}
        user_data = data.get('user_data', {})
        risk_results = data.get('risks', {})
        explanations = data.get('explanations', {})
        
        # Generate a session ID if not provided
        session_id = data.get('session_id') or str(uuid.uuid4())
        
        user_id = data.get('user_id') or user_data.get('user_id') or session_id
        risk_score = data.get('risk_score')
        if risk_score is None:
            risk_score = compute_risk_score(risk_results)

        # Save to database
        storage = get_report_storage()
        report_id = storage.save_report(session_id, user_data, risk_results, explanations, user_id=user_id, risk_score=risk_score)
        
        if report_id:
            return jsonify({
                "success": True,
                "report_id": report_id,
                "session_id": session_id,
                "message": "Report saved successfully"
            })
        else:
            return jsonify({
                "success": False,
                "error": "Failed to save report"
            }), 500
    
    except Exception as e:
        error_msg = f"Error saving report: {str(e)}"
        print(f"[ERROR] {error_msg}")
        return jsonify({"error": error_msg}), 500


def compute_risk_score(risk_results):
    """Compute a single numeric risk score from available risks (0-1)."""
    try:
        values = []
        for key in ('heart_risk', 'diabetes_risk'):
            val = risk_results.get(key)
            if isinstance(val, (int, float)):
                values.append(float(val))
        if not values:
            return None
        return float(np.mean(values))
    except Exception:
        return None


def _parse_numeric(value):
    try:
        if value is None:
            return None
        if isinstance(value, (int, float)):
            return float(value)
        if isinstance(value, str) and '/' in value:
            part = value.split('/')[0].strip()
            return float(part)
        return float(value)
    except Exception:
        return None


def compare_with_previous(last_report, user_data, risk_score):
    """Compare current report with previous values if available."""
    if not last_report:
        return None

    current_glucose = _parse_numeric(user_data.get('glucose'))
    current_bp = _parse_numeric(user_data.get('bp') or user_data.get('blood_pressure'))
    current_bmi = _parse_numeric(user_data.get('bmi'))

    prev_risk_score = _parse_numeric(last_report.get('risk_score'))
    prev_glucose = _parse_numeric(last_report.get('user_glucose'))
    prev_bp = _parse_numeric(last_report.get('user_bp'))
    prev_bmi = _parse_numeric(last_report.get('user_bmi'))

    comparison = {}

    if risk_score is not None and prev_risk_score is not None:
        delta = (risk_score - prev_risk_score) * 100
        comparison['risk_change'] = f"{delta:+.0f}%"

    if current_glucose is not None and prev_glucose is not None:
        delta = current_glucose - prev_glucose
        comparison['glucose_change'] = f"{delta:+.0f}"

    if current_bp is not None and prev_bp is not None:
        delta = current_bp - prev_bp
        comparison['bp_change'] = f"{delta:+.0f}"

    if current_bmi is not None and prev_bmi is not None:
        delta = current_bmi - prev_bmi
        comparison['bmi_change'] = f"{delta:+.1f}"

    return comparison or None


def build_recommendations(risk_results):
    """Generate simple lifestyle recommendations based on risk levels."""
    recs = []
    heart_risk = risk_results.get('heart_risk') or 0
    diabetes_risk = risk_results.get('diabetes_risk') or 0

    if heart_risk > 0.3 or diabetes_risk > 0.3:
        recs.append('Adopt a balanced diet rich in fruits, vegetables, and whole grains.')
        recs.append('Engage in regular physical activity (at least 150 minutes per week).')
        recs.append('Avoid smoking and limit alcohol consumption.')
    else:
        recs.append('Maintain your current healthy lifestyle!')

    if risk_results.get('overall_risk') == 'High':
        recs.append('Consult a healthcare professional or specialist for further evaluation.')
    elif risk_results.get('overall_risk') == 'Moderate':
        recs.append('Consider a preventive checkup with your doctor.')

    return recs


@app.route('/api/download-report/<int:report_id>', methods=['GET'])
def api_download_report(report_id):
    """Download a health risk assessment report as PDF."""
    try:
        # Retrieve report from database
        storage = get_report_storage()
        report = storage.get_report(report_id)
        
        if not report:
            return jsonify({"error": "Report not found"}), 404
        
        # Parse report data
        user_data = json.loads(report['raw_input'])
        risk_results = {
            'heart_risk': report['heart_risk'],
            'diabetes_risk': report['diabetes_risk'],
            'overall_risk': report['overall_risk'],
            'confidence': report['confidence'],
            'risk_factors': json.loads(report['risk_factors']),
            'specialists': json.loads(report['specialists'])
        }
        explanations = json.loads(report['explanations'])
        
        # Generate PDF
        pdf_gen = get_pdf_generator()
        if not pdf_gen:
            return jsonify({
                "error": "PDF generation not available. Install reportlab: pip install reportlab"
            }), 500
        
        pdf_buffer = pdf_gen.generate_report(user_data, risk_results, explanations)
        
        # Return PDF file
        return send_file(
            pdf_buffer,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f'health_report_{report_id}_{report["created_at"].split()[0]}.pdf'
        )
    
    except Exception as e:
        error_msg = f"Error generating PDF report: {str(e)}"
        print(f"[ERROR] {error_msg}")
        return jsonify({"error": error_msg}), 500


@app.route('/api/reports/<session_id>', methods=['GET'])
def api_get_session_reports(session_id):
    """Retrieve all reports for a specific session."""
    try:
        storage = get_report_storage()
        reports = storage.get_reports_by_session(session_id)
        
        return jsonify({
            "session_id": session_id,
            "reports": reports,
            "count": len(reports)
        })
    
    except Exception as e:
        error_msg = f"Error retrieving reports: {str(e)}"
        print(f"[ERROR] {error_msg}")
        return jsonify({"error": error_msg}), 500


@app.route('/api/get-reports', methods=['GET'])
def api_get_user_reports():
    """Retrieve all reports for a specific user_id."""
    try:
        user_id = request.args.get('user_id')
        if not user_id:
            return jsonify({"error": "user_id parameter is required"}), 400
        
        storage = get_report_storage()
        reports = storage.get_reports_by_user_id(user_id)
        
        return jsonify({
            "user_id": user_id,
            "reports": reports,
            "count": len(reports)
        })
    
    except Exception as e:
        error_msg = f"Error retrieving user reports: {str(e)}"
        print(f"[ERROR] {error_msg}")
        return jsonify({"error": error_msg}), 500


@app.route('/api/compare-reports', methods=['GET'])
def api_compare_reports():
    """Get comparison between last two reports for a user."""
    try:
        user_id = request.args.get('user_id')
        if not user_id:
            return jsonify({"error": "user_id parameter is required"}), 400
        
        storage = get_report_storage()
        reports = storage.get_reports_by_user_id(user_id, limit=2)
        
        if len(reports) < 2:
            return jsonify({
                "user_id": user_id,
                "comparison": None,
                "message": "Need at least 2 reports to show comparison"
            })
        
        # Reports are ordered by most recent first
        current = reports[0]
        previous = reports[1]
        
        # Calculate changes
        comparison = {}
        
        # Risk change
        if current.get('risk_score') is not None and previous.get('risk_score') is not None:
            risk_change = (current['risk_score'] - previous['risk_score']) * 100
            comparison['risk_change'] = f"{'+' if risk_change >= 0 else ''}{risk_change:.0f}%"
        
        # Glucose change
        glucose_curr = _parse_numeric(current.get('user_glucose'))
        glucose_prev = _parse_numeric(previous.get('user_glucose'))
        if glucose_curr is not None and glucose_prev is not None:
            glucose_change = glucose_curr - glucose_prev
            comparison['glucose_change'] = f"{'+' if glucose_change >= 0 else ''}{glucose_change:.0f}"
        
        # BP change - extract systolic from "140/90" format
        bp_curr = _parse_numeric(current.get('user_bp'))
        bp_prev = _parse_numeric(previous.get('user_bp'))
        if bp_curr is not None and bp_prev is not None:
            bp_change = bp_curr - bp_prev
            comparison['bp_change'] = f"{'+' if bp_change >= 0 else ''}{bp_change:.0f}"
        
        # BMI change
        bmi_curr = _parse_numeric(current.get('user_bmi'))
        bmi_prev = _parse_numeric(previous.get('user_bmi'))
        if bmi_curr is not None and bmi_prev is not None:
            bmi_change = bmi_curr - bmi_prev
            comparison['bmi_change'] = f"{'+' if bmi_change >= 0 else ''}{bmi_change:.1f}"
        
        return jsonify({
            "user_id": user_id,
            "comparison": comparison,
            "current_report": current,
            "previous_report": previous
        })
    
    except Exception as e:
        error_msg = f"Error comparing reports: {str(e)}"
        print(f"[ERROR] {error_msg}")
        return jsonify({"error": error_msg}), 500


MONITOR_DB_PATH = os.path.join(base_dir, 'results', 'health_monitor.db')
GOOGLE_SCOPES = [
    'https://www.googleapis.com/auth/fitness.heart_rate.read',
    'https://www.googleapis.com/auth/fitness.activity.read',
]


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
        print(f"[DEBUG] Model: {model_name}, Input: {inputs}")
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


# ===== ADMIN ENDPOINTS =====
@app.route('/api/results', methods=['GET'])
def get_results():
    """Get all saved health prediction results."""
    results = get_all_health_results()
    return jsonify(results)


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


# === DEBUG: Print all registered routes at startup ===
print('Registered routes:')
for rule in app.url_map.iter_rules():
    print(rule)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False, use_reloader=False)
