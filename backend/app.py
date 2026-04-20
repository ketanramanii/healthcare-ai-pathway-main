import os
import pickle
import traceback
import sqlite3
import time
import uuid
import smtplib
import secrets
import hashlib
from urllib.parse import urlencode
from email.message import EmailMessage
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
from health_risk_engine.report_storage import get_report_storage, get_activity_logger
from health_risk_engine.pdf_generator import get_pdf_generator
from health_risk_engine.pdf_parser import map_to_model_features
from upload_routes import upload_bp

# === Import validators for data quality ===
from api.validators import prepare_prediction_input

app = Flask(__name__, static_folder=None)
# Configure CORS - allow all origins for local development
CORS(app, 
     origins=["*"],
     allow_headers=["Content-Type", "Authorization"],
     methods=["GET", "POST", "OPTIONS"],
     supports_credentials=False)

# === Register Blueprints ===
app.register_blueprint(upload_bp)

# ===== BASE CONFIG =====
base_dir = os.path.dirname(os.path.abspath(__file__))
TEMPLATE_DIR = os.path.join(base_dir, '..', 'health', 'template')
TEMPLATE_CSS_DIR = os.path.join(TEMPLATE_DIR, 'css')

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
    return send_from_directory(TEMPLATE_DIR, 'unified-health-dashboard.html')


@app.route('/home')
@app.route('/health/template/home.html')
def home_dashboard():
    """Serve the main home dashboard page from health/template."""
    candidate = os.path.join(TEMPLATE_DIR, 'home.html')
    if os.path.exists(candidate):
        return send_file(candidate)
    return jsonify({"error": "home.html not found"}), 404


def _serve_health_template(filename):
    """Serve a page from the single health/template directory."""
    candidate = os.path.join(TEMPLATE_DIR, filename)
    if os.path.exists(candidate):
        return send_file(candidate)
    return jsonify({"error": f"{filename} not found"}), 404


@app.route('/css/<path:filename>')
def template_css(filename):
    """Serve shared theme CSS from the unified template directory."""
    return send_from_directory(TEMPLATE_CSS_DIR, filename)


@app.route('/bluetooth-health-service.js')
def bluetooth_health_service_js():
    """Serve shared JS assets referenced by templates."""
    return send_from_directory(TEMPLATE_DIR, 'bluetooth-health-service.js')


@app.route('/health/template/ai-disease-predictor.html')
@app.route('/ai-disease-predictor')
def ai_disease_predictor_page():
    return _serve_health_template('ai-disease-predictor.html')


@app.route('/health/template/health-risk-predictor.html')
@app.route('/health-risk-predictor')
def health_risk_predictor_page():
    """DEPRECATED: Redirect to unified dashboard instead"""
    from flask import redirect
    return redirect('/dashboard', code=301)


@app.route('/health/template/schedule-test.html')
@app.route('/schedule-test')
def schedule_test_page():
    return _serve_health_template('schedule-test.html')


@app.route('/health/template/book-appointment.html')
@app.route('/book-appointment')
def book_appointment_page():
    return _serve_health_template('book-appointment.html')


@app.route('/health/template/health-plan-medication.html')
@app.route('/health-plan-medication')
def health_plan_medication_page():
    return _serve_health_template('health-plan-medication.html')


@app.route('/health/template/health-history.html')
@app.route('/health-history')
def health_history_page():
    return _serve_health_template('health-history.html')


@app.route('/health/template/notifications-center.html')
@app.route('/notifications-center')
def notifications_center_page():
    return _serve_health_template('notifications-center.html')


@app.route('/health/template/login.html')
@app.route('/login')
def login_page():
    return _serve_health_template('login.html')


@app.route('/health/template/emergency.html')
@app.route('/emergency')
def emergency_page():
    return _serve_health_template('emergency.html')


# === File Upload & Parsing API ===
# Moved to after /api/health-risk endpoint for proper routing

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
        
        raw_user_data = request.get_json() or {}
        # Defensive: only allow dict
        if not isinstance(raw_user_data, dict):
            return jsonify({"error": "Expected JSON object body."}), 400
        
        print(f"[DEBUG] Received user data: {raw_user_data}")
        
        # ✅ NEW: Validate and impute missing values with realistic defaults
        # Determine model type from data
        model_type = 'heart' if 'age' in raw_user_data else 'diabetes'
        validation_result = prepare_prediction_input(raw_user_data, model_type)
        
        user_data = validation_result['data']  # Use imputed data
        confidence = validation_result['confidence']
        missing_features = validation_result['missing_features']
        quality = validation_result['quality']
        data_warnings = validation_result['warnings']
        recommendation = validation_result['recommendation']
        
        print(f"[VALIDATION] Confidence: {confidence}, Quality: {quality}")
        print(f"[VALIDATION] Missing features: {missing_features}")
        
        # Run risk calculation with validated/imputed data
        risk_results = calculate_health_risk(user_data)
        print(f"[DEBUG] Risk results: {risk_results}")
        
        explanations = explain_risk(risk_results, user_data)
        print(f"[DEBUG] Explanations: {explanations}")

        risk_score = compute_risk_score(risk_results)
        recommendations = build_recommendations(risk_results)

        user_id = raw_user_data.get('user_id') or raw_user_data.get('session_id')
        comparison = None
        message = None
        insights = []
        previous_report = None
        
        if user_id:
            storage = get_report_storage()
            previous_report = storage.get_last_report(user_id)
            comparison = compare_with_previous(previous_report, raw_user_data, risk_score)
            
            # Generate advanced insights
            insights = generate_advanced_insights(risk_results, raw_user_data, previous_report)
            
            if comparison is None:
                message = "This is your first report. Future reports will show trends and improvements."
            else:
                message = "Comparing with your previous assessment..."
        else:
            message = "Health tracking started. Future reports will show trends."
            insights = generate_advanced_insights(risk_results, raw_user_data, None)
        
        # ✅ NEW: Enhanced response with data quality information
        response_data = {
            "risks": risk_results,
            "risk_score": risk_score,
            "explanations": explanations,
            "recommendations": recommendations,
            "comparison": comparison,
            "message": message,
            "insights": insights,
            # ✅ NEW FIELDS FOR TRANSPARENCY
            "data_quality": {
                "confidence": confidence,
                "confidence_score": validation_result['confidence_score'],
                "quality": quality,
                "missing_features": missing_features,
                "recommendation": recommendation
            }
        }
        
        # Add warnings if there are range issues
        if data_warnings:
            response_data["data_quality"]["warnings"] = data_warnings
        
        # Add note if prediction based on limited data
        if confidence == 'LOW':
            response_data["note"] = "Approximate prediction based on limited data. Upload medical report for better accuracy."
        
        return jsonify(response_data)
    except Exception as e:
        error_msg = f"Error calculating health risk: {str(e)}"
        print(f"[ERROR] {error_msg}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": error_msg}), 500


# NOTE: /api/parse-report endpoint is now provided by upload_bp Blueprint
# (see upload_routes.py) for proper routing in Flask/Werkzeug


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

        # ✅ FIX: Ensure risk_results has all required fields with correct types
        # Ensure confidence is present (from new system or use 'MEDIUM' as default)
        if 'confidence' not in risk_results or risk_results['confidence'] is None:
            risk_results['confidence'] = 'MEDIUM'
        
        # Ensure risk_factors is present
        if 'risk_factors' not in risk_results or risk_results['risk_factors'] is None:
            risk_results['risk_factors'] = []
        
        # Ensure specialists is present
        if 'specialists' not in risk_results or risk_results['specialists'] is None:
            risk_results['specialists'] = []
        
        # Convert numeric overall_risk to string for TEXT column compatibility
        # The database column is TEXT, so convert 0.315 -> "0.315" or "Moderate"
        if isinstance(risk_results.get('overall_risk'), (int, float)):
            numeric_risk = float(risk_results['overall_risk'])
            # Store numeric value as string (or use category if available)
            risk_results['overall_risk'] = str(numeric_risk)
            print(f"[DEBUG] Converted numeric overall_risk {numeric_risk} to string for storage")
        
        print(f"[DEBUG] Risk results prepared for save: {list(risk_results.keys())}")
        print(f"[DEBUG] Confidence: {risk_results.get('confidence')}, Heart: {risk_results.get('heart_risk')}, Diabetes: {risk_results.get('diabetes_risk')}, Overall: {risk_results.get('overall_risk')}")

        # Save to database
        storage = get_report_storage()
        print(f"[DEBUG] Calling storage.save_report...")
        report_id = storage.save_report(session_id, user_data, risk_results, explanations, user_id=user_id, risk_score=risk_score)
        print(f"[DEBUG] storage.save_report returned: {report_id}")
        
        if report_id:
            print(f"[OK] Report saved with ID: {report_id}")
            return jsonify({
                "success": True,
                "report_id": report_id,
                "session_id": session_id,
                "message": "Report saved successfully"
            })
        else:
            print(f"[ERROR] storage.save_report returned None")
            return jsonify({
                "success": False,
                "error": "Failed to save report to database (storage returned None)"
            }), 500
    
    except Exception as e:
        error_msg = f"Error saving report: {str(e)}"
        print(f"[ERROR] {error_msg}")
        import traceback
        tb = traceback.format_exc()
        print(tb)
        return jsonify({
            "success": False, 
            "error": error_msg,
            "traceback": tb
        }), 500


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


@app.route('/api/health-history', methods=['GET'])
def api_health_history_summary():
    """Return latest and previous health reports for dashboard summary cards."""
    try:
        user_id = request.args.get('user_id')
        if not user_id:
            return jsonify({"error": "user_id parameter is required"}), 400

        storage = get_report_storage()
        reports = storage.get_reports_by_user_id(user_id, limit=2)

        return jsonify({
            "user_id": user_id,
            "latest": reports[0] if len(reports) >= 1 else None,
            "previous": reports[1] if len(reports) >= 2 else None,
            "count": len(reports)
        })
    except Exception as e:
        error_msg = f"Error retrieving health history: {str(e)}"
        print(f"[ERROR] {error_msg}")
        return jsonify({"error": error_msg}), 500


def _raw_chart_number(value):
    """Return the raw numeric DB value, preserving missing/blank values as None."""
    if value is None:
        return None
    if isinstance(value, str):
        value = value.strip()
        if not value:
            return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _raw_bp_systolic(value):
    """Extract systolic BP from raw DB values such as 120 or '120/80'."""
    if value is None:
        return None
    if isinstance(value, str):
        value = value.strip()
        if not value:
            return None
        value = value.split('/', 1)[0].strip()
    return _raw_chart_number(value)


def _chart_sort_key(report):
    created_at = report.get('created_at')
    if not created_at:
        return ''
    return str(created_at)


def _build_raw_chart_series(reports):
    chart_data = {
        "dates": [],
        "risk_scores": [],
        "glucose": [],
        "bp_systolic": [],
        "bmi": []
    }

    for report in sorted(reports, key=_chart_sort_key):
        chart_data["dates"].append(report.get('created_at'))
        # Keep risk score in decimal format (0-1 range) for proper scaling
        # Display will format as percentages
        chart_data["risk_scores"].append(_raw_chart_number(report.get('risk_score')))
        chart_data["glucose"].append(_raw_chart_number(report.get('user_glucose')))
        chart_data["bp_systolic"].append(_raw_bp_systolic(report.get('user_bp')))
        chart_data["bmi"].append(_raw_chart_number(report.get('user_bmi')))

    return chart_data


@app.route('/api/dashboard/trends', methods=['GET'])
@app.route('/api/health-trends', methods=['GET'])
def api_raw_health_trends():
    """Return raw DB health values as aligned arrays for chart plotting."""
    try:
        user_id = request.args.get('user_id')
        if not user_id:
            return jsonify({"error": "user_id parameter is required"}), 400

        days = request.args.get('days', default=None, type=int)
        storage = get_report_storage()
        reports = storage.get_reports_by_user_id(user_id)

        if days is not None:
            from datetime import datetime, timedelta
            cutoff_date = datetime.now() - timedelta(days=days)
            filtered_reports = []
            for report in reports:
                created_at = report.get('created_at')
                try:
                    report_date = datetime.fromisoformat(str(created_at).replace('Z', '+00:00'))
                    report_date = report_date.replace(tzinfo=None)
                except (TypeError, ValueError):
                    continue
                if report_date >= cutoff_date:
                    filtered_reports.append(report)
            reports = filtered_reports

        return jsonify(_build_raw_chart_series(reports))

    except Exception as e:
        error_msg = f"Error retrieving health trends: {str(e)}"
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


@app.route('/api/health-plan/latest', methods=['GET'])
def api_health_plan_latest():
    """Get the latest health report for personalized health plan generation."""
    try:
        user_id = request.args.get('user_id')
        if not user_id:
            return jsonify({"error": "user_id parameter is required"}), 400
        
        storage = get_report_storage()
        latest_report = storage.get_last_report(user_id)
        
        if not latest_report:
            return jsonify({
                "success": False,
                "message": "No health data available",
                "data": None
            })
        
        # Parse numeric values
        return jsonify({
            "success": True,
            "data": latest_report,
            "parsed": {
                "age": _parse_numeric(latest_report.get('user_age')),
                "bmi": _parse_numeric(latest_report.get('user_bmi')),
                "glucose": _parse_numeric(latest_report.get('user_glucose')),
                "bp": _parse_numeric(latest_report.get('user_bp')),
                "smoking": latest_report.get('user_smoking', 'No').lower(),
                "diabetes_risk": _parse_numeric(latest_report.get('diabetes_risk')),
                "heart_risk": _parse_numeric(latest_report.get('heart_risk')),
                "created_at": latest_report.get('created_at')
            }
        })
    
    except Exception as e:
        error_msg = f"Error fetching health plan data: {str(e)}"
        print(f"[ERROR] {error_msg}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": error_msg}), 500


@app.route('/api/daily-activity/log', methods=['POST'])
def api_log_daily_activity():
    """Log daily activity (steps, water, sleep, exercise)."""
    try:
        data = request.get_json() or {}
        user_id = data.get('user_id')
        log_date = data.get('log_date')
        
        if not user_id or not log_date:
            return jsonify({"error": "user_id and log_date are required"}), 400
        
        activity_logger = get_activity_logger()
        log_id = activity_logger.log_activity(
            user_id=user_id,
            log_date=log_date,
            steps=data.get('steps'),
            water_glasses=data.get('water_glasses'),
            sleep_hours=data.get('sleep_hours'),
            active_minutes=data.get('active_minutes'),
            exercise_minutes=data.get('exercise_minutes'),
            notes=data.get('notes')
        )
        
        if log_id:
            return jsonify({
                "success": True,
                "log_id": log_id,
                "message": f"Activity logged for {log_date}"
            })
        else:
            return jsonify({"success": False, "error": "Failed to log activity"}), 500
    
    except Exception as e:
        error_msg = f"Error logging daily activity: {str(e)}"
        print(f"[ERROR] {error_msg}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": error_msg}), 500


@app.route('/api/daily-activity/today', methods=['GET'])
def api_get_today_activity():
    """Get today's activity log."""
    try:
        from datetime import date
        user_id = request.args.get('user_id')
        if not user_id:
            return jsonify({"error": "user_id parameter is required"}), 400
        
        today = str(date.today())
        activity_logger = get_activity_logger()
        log = activity_logger.get_daily_log(user_id, today)
        
        return jsonify({
            "success": True,
            "log": log,
            "date": today
        })
    
    except Exception as e:
        error_msg = f"Error fetching today's activity: {str(e)}"
        print(f"[ERROR] {error_msg}")
        return jsonify({"error": error_msg}), 500


@app.route('/api/daily-activity/week', methods=['GET'])
def api_get_weekly_activity():
    """Get weekly activity and progress toward goals."""
    try:
        from datetime import date
        user_id = request.args.get('user_id')
        if not user_id:
            return jsonify({"error": "user_id parameter is required"}), 400
        
        # Get optional goal parameters
        step_goal = int(request.args.get('step_goal', 70000))
        water_goal = int(request.args.get('water_goal', 8))
        sleep_goal = int(request.args.get('sleep_goal', 49))  # 7 hours * 7 days
        exercise_goal = int(request.args.get('exercise_goal', 150))
        
        today = str(date.today())
        activity_logger = get_activity_logger()
        
        logs = activity_logger.get_weekly_logs(user_id, today)
        progress = activity_logger.calculate_weekly_progress(
            user_id, today,
            step_goal=step_goal,
            water_goal=water_goal,
            sleep_goal=sleep_goal,
            exercise_goal=exercise_goal
        )
        
        return jsonify({
            "success": True,
            "logs": logs,
            "progress": progress,
            "end_date": today
        })
    
    except Exception as e:
        error_msg = f"Error fetching weekly activity: {str(e)}"
        print(f"[ERROR] {error_msg}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": error_msg}), 500


# ==== MEDICATION & REMINDER ENDPOINTS ====

@app.route('/api/medications/add', methods=['POST'])
def api_add_medication():
    """Add a new medication for a user."""
    try:
        data = request.get_json() or {}
        user_id = data.get('user_id')
        medication_name = data.get('medication_name')
        dosage = data.get('dosage')
        scheduled_time = data.get('scheduled_time')  # HH:MM format
        
        if not all([user_id, medication_name, dosage, scheduled_time]):
            return jsonify({"error": "user_id, medication_name, dosage, and scheduled_time are required"}), 400
        
        storage = get_report_storage()
        med_id = storage.add_medication(
            user_id=user_id,
            medication_name=medication_name,
            dosage=dosage,
            scheduled_time=scheduled_time,
            frequency=data.get('frequency', 'daily'),
            notes=data.get('notes')
        )
        
        if med_id:
            return jsonify({
                "success": True,
                "medication_id": med_id,
                "message": f"Medication '{medication_name}' added successfully"
            })
        else:
            return jsonify({"success": False, "error": "Failed to add medication"}), 500
    
    except Exception as e:
        error_msg = f"Error adding medication: {str(e)}"
        print(f"[ERROR] {error_msg}")
        return jsonify({"error": error_msg}), 500


@app.route('/api/medications/list', methods=['GET'])
def api_get_medications():
    """Get all medications for a user."""
    try:
        user_id = request.args.get('user_id')
        if not user_id:
            return jsonify({"error": "user_id parameter is required"}), 400
        
        storage = get_report_storage()
        medications = storage.get_user_medications(user_id)
        
        return jsonify({
            "success": True,
            "medications": medications,
            "count": len(medications)
        })
    
    except Exception as e:
        error_msg = f"Error fetching medications: {str(e)}"
        print(f"[ERROR] {error_msg}")
        return jsonify({"error": error_msg}), 500


@app.route('/api/medications/today', methods=['GET'])
def api_medications_today():
    """Read-only list and summary of today's medication doses."""
    try:
        from datetime import datetime

        user_id = request.args.get('user_id')
        if not user_id:
            return jsonify({"error": "user_id parameter is required"}), 400

        storage = get_report_storage()
        today = datetime.now().strftime('%Y-%m-%d')
        current_time = datetime.now().strftime('%H:%M')

        with sqlite3.connect(storage.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                """
                SELECT
                    m.id,
                    m.user_id,
                    m.medication_name,
                    m.medication_name AS name,
                    m.dosage,
                    m.scheduled_time,
                    m.scheduled_time AS time,
                    m.frequency,
                    m.notes,
                    ? AS date,
                    CASE WHEN mt.id IS NULL THEN 'pending' ELSE 'taken' END AS status,
                    mt.taken_at
                FROM medications m
                LEFT JOIN medication_taken mt
                  ON mt.medication_id = m.id
                 AND mt.user_id = m.user_id
                 AND mt.taken_date = ?
                WHERE m.user_id = ?
                ORDER BY
                  CASE
                    WHEN mt.id IS NULL AND m.scheduled_time >= ? THEN 0
                    WHEN mt.id IS NULL THEN 1
                    ELSE 2
                  END,
                  m.scheduled_time ASC
                """,
                (today, today, user_id, current_time),
            ).fetchall()

            medications = [dict(row) for row in rows]
        pending = [med for med in medications if med.get('status') == 'pending']
        next_medication = pending[0] if pending else None

        return jsonify({
            "success": True,
            "medications": medications,
            "next_medication": next_medication,
            "remaining_doses": len(pending),
            "date": today
        })

    except Exception as e:
        error_msg = f"Error fetching today's medications: {str(e)}"
        print(f"[ERROR] {error_msg}")
        return jsonify({"error": error_msg}), 500


@app.route('/api/medications/mark-taken', methods=['POST'])
def api_mark_medication_taken():
    """Mark a medication as taken on a specific date."""
    try:
        data = request.get_json() or {}
        user_id = data.get('user_id')
        medication_id = data.get('medication_id')
        taken_date = data.get('taken_date')  # YYYY-MM-DD format
        
        if not all([user_id, medication_id, taken_date]):
            return jsonify({"error": "user_id, medication_id, and taken_date are required"}), 400
        
        storage = get_report_storage()
        result = storage.mark_medication_taken(user_id, medication_id, taken_date)
        
        if result is not None:
            return jsonify({
                "success": True,
                "message": "Medication marked as taken"
            })
        else:
            return jsonify({"success": False, "error": "Failed to mark medication as taken"}), 500
    
    except Exception as e:
        error_msg = f"Error marking medication as taken: {str(e)}"
        print(f"[ERROR] {error_msg}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": error_msg}), 500


@app.route('/api/reminders', methods=['GET'])
def api_get_reminders():
    """Get all reminders (medication + smart activity/glucose reminders)."""
    try:
        user_id = request.args.get('user_id')
        if not user_id:
            return jsonify({"error": "user_id parameter is required"}), 400
        
        storage = get_report_storage()
        
        # Get both medication and smart reminders
        medication_reminders = storage.get_medication_reminders(user_id)
        smart_reminders = storage.get_smart_reminders(user_id)
        
        all_reminders = medication_reminders + smart_reminders
        
        return jsonify({
            "success": True,
            "reminders": all_reminders,
            "count": len(all_reminders),
            "medication_count": len(medication_reminders),
            "smart_count": len(smart_reminders)
        })
    
    except Exception as e:
        error_msg = f"Error fetching reminders: {str(e)}"
        print(f"[ERROR] {error_msg}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": error_msg}), 500


@app.route('/api/activity-tracking/update', methods=['POST'])
def api_update_activity_tracking():
    """Update activity/glucose check tracking timestamp."""
    try:
        data = request.get_json() or {}
        user_id = data.get('user_id')
        activity_type = data.get('type', 'activity')  # 'activity' or 'glucose'
        
        if not user_id:
            return jsonify({"error": "user_id is required"}), 400
        
        storage = get_report_storage()
        success = storage.update_activity_tracking(user_id, activity_type)
        
        if success:
            return jsonify({
                "success": True,
                "message": f"{activity_type.capitalize()} tracking updated"
            })
        else:
            return jsonify({"success": False, "error": "Failed to update tracking"}), 500
    
    except Exception as e:
        error_msg = f"Error updating activity tracking: {str(e)}"
        print(f"[ERROR] {error_msg}")
        return jsonify({"error": error_msg}), 500


MONITOR_DB_PATH = os.path.join(base_dir, 'health_reports.db')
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

EMAIL_OTP_TTL_SECONDS = 600
EMAIL_OTP_RESEND_COOLDOWN_SECONDS = 60
EMAIL_OTP_MAX_ATTEMPTS = 5


def _normalize_email(email_value):
    return (email_value or '').strip().lower()


def _generate_otp_code():
    return f"{secrets.randbelow(1000000):06d}"


def _hash_otp(email_value, otp_code):
    material = f"{email_value}:{otp_code}".encode('utf-8')
    return hashlib.sha256(material).hexdigest()


def _cleanup_expired_email_otps():
    now = int(time.time())
    with sqlite3.connect(MONITOR_DB_PATH) as conn:
        conn.execute("DELETE FROM email_otps WHERE expires_at < ?", (now,))
        conn.commit()


def _get_email_otp_record(email):
    with sqlite3.connect(MONITOR_DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute(
            """
            SELECT email, otp_hash, expires_at, attempts, verified, last_sent_at, verified_at
            FROM email_otps
            WHERE email = ?
            """,
            (email,),
        ).fetchone()
    return dict(row) if row else None


def _upsert_email_otp_record(email, otp_hash, expires_at, last_sent_at):
    with sqlite3.connect(MONITOR_DB_PATH) as conn:
        conn.execute(
            """
            INSERT INTO email_otps (email, otp_hash, expires_at, attempts, verified, last_sent_at, verified_at)
            VALUES (?, ?, ?, 0, 0, ?, NULL)
            ON CONFLICT(email) DO UPDATE SET
                otp_hash = excluded.otp_hash,
                expires_at = excluded.expires_at,
                attempts = 0,
                verified = 0,
                last_sent_at = excluded.last_sent_at,
                verified_at = NULL
            """,
            (email, otp_hash, expires_at, last_sent_at),
        )
        conn.commit()


def _delete_email_otp_record(email):
    with sqlite3.connect(MONITOR_DB_PATH) as conn:
        conn.execute("DELETE FROM email_otps WHERE email = ?", (email,))
        conn.commit()


def _increment_email_otp_attempts(email):
    with sqlite3.connect(MONITOR_DB_PATH) as conn:
        conn.execute("UPDATE email_otps SET attempts = attempts + 1 WHERE email = ?", (email,))
        conn.commit()


def _mark_email_otp_verified(email):
    verified_at = int(time.time())
    with sqlite3.connect(MONITOR_DB_PATH) as conn:
        conn.execute(
            "UPDATE email_otps SET verified = 1, verified_at = ? WHERE email = ?",
            (verified_at, email),
        )
        conn.commit()


def _send_email_otp_via_smtp(receiver_email, otp_code):
    smtp_host = os.environ.get('EMAIL_OTP_SMTP_HOST', 'smtp.gmail.com')
    smtp_port = int(os.environ.get('EMAIL_OTP_SMTP_PORT', '587'))
    sender_email = os.environ.get('EMAIL_OTP_SENDER')
    sender_password = os.environ.get('EMAIL_OTP_PASSWORD')

    if not sender_email or not sender_password:
        raise ValueError('EMAIL_OTP_SENDER and EMAIL_OTP_PASSWORD must be configured in environment.')

    msg = EmailMessage()
    msg['Subject'] = 'AI Healthcare Email OTP'
    msg['From'] = sender_email
    msg['To'] = receiver_email
    msg.set_content(
        f"Your AI Healthcare verification code is: {otp_code}\n\n"
        f"This OTP is valid for {EMAIL_OTP_TTL_SECONDS // 60} minutes.\n"
        "If you did not request this code, please ignore this email."
    )

    with smtplib.SMTP(smtp_host, smtp_port, timeout=30) as server:
        server.starttls()
        server.login(sender_email, sender_password)
        server.send_message(msg)


@app.route('/auth/email-otp/send', methods=['POST'])
def send_email_otp():
    """Send 6-digit OTP to user's email via SMTP."""
    payload = request.get_json() or {}
    email = _normalize_email(payload.get('email'))

    if not email or '@' not in email:
        return jsonify({'error': 'Valid email is required'}), 400

    _cleanup_expired_email_otps()
    now = int(time.time())
    existing = _get_email_otp_record(email)

    if existing and int(existing.get('last_sent_at', 0)) + EMAIL_OTP_RESEND_COOLDOWN_SECONDS > now:
        wait_for = int(existing.get('last_sent_at', 0)) + EMAIL_OTP_RESEND_COOLDOWN_SECONDS - now
        return jsonify({'error': f'Please wait {wait_for}s before requesting another OTP.'}), 429

    otp_code = _generate_otp_code()
    otp_hash = _hash_otp(email, otp_code)
    expires_at = now + EMAIL_OTP_TTL_SECONDS

    try:
        _send_email_otp_via_smtp(email, otp_code)
        _upsert_email_otp_record(email, otp_hash, expires_at, now)
        print(f"[OK] Email OTP sent to {email}")
    except Exception as exc:
        print(f"[ERROR] Email OTP send failed for {email}: {exc}")
        return jsonify({'error': f'Failed to send OTP email: {str(exc)}'}), 500

    response = {'success': True, 'message': 'Email OTP sent successfully'}
    if os.environ.get('EMAIL_OTP_DEBUG', '').strip().lower() in ('1', 'true', 'yes'):
        response['debug_otp'] = otp_code
    return jsonify(response)


@app.route('/auth/email-otp/verify', methods=['POST'])
def verify_email_otp():
    """Verify submitted email OTP and mark email as verified for signup."""
    payload = request.get_json() or {}
    email = _normalize_email(payload.get('email'))
    otp_code = (payload.get('otp') or '').strip()

    if not email or '@' not in email:
        return jsonify({'error': 'Valid email is required'}), 400
    if not otp_code or not otp_code.isdigit() or len(otp_code) != 6:
        return jsonify({'error': 'OTP must be a 6-digit code'}), 400

    _cleanup_expired_email_otps()
    entry = _get_email_otp_record(email)
    if not entry:
        return jsonify({'error': 'No active OTP found. Please request OTP again.'}), 400

    if int(entry.get('expires_at', 0)) < int(time.time()):
        _delete_email_otp_record(email)
        return jsonify({'error': 'OTP has expired. Please request a new one.'}), 400

    attempts = int(entry.get('attempts', 0))
    if attempts >= EMAIL_OTP_MAX_ATTEMPTS:
        _delete_email_otp_record(email)
        return jsonify({'error': 'Too many failed attempts. Please request a new OTP.'}), 429

    if _hash_otp(email, otp_code) != entry.get('otp_hash'):
        _increment_email_otp_attempts(email)
        return jsonify({'error': 'Invalid OTP'}), 400

    _mark_email_otp_verified(email)
    return jsonify({'success': True, 'message': 'Email OTP verified'})


def is_email_otp_verified(email_value):
    """Check if email OTP has been verified and is still valid."""
    email = _normalize_email(email_value)
    entry = _get_email_otp_record(email)
    if not entry:
        return False
    if int(entry.get('expires_at', 0)) < int(time.time()):
        _delete_email_otp_record(email)
        return False
    return bool(entry.get('verified', False))


@app.route('/auth/email-otp/consume', methods=['POST'])
def consume_email_otp():
    """Consume and delete a verified email OTP after successful account creation."""
    payload = request.get_json() or {}
    email = _normalize_email(payload.get('email'))

    if not email or '@' not in email:
        return jsonify({'error': 'Valid email is required'}), 400

    _cleanup_expired_email_otps()
    if not is_email_otp_verified(email):
        return jsonify({'error': 'No verified OTP available for this email'}), 400

    _delete_email_otp_record(email)
    return jsonify({'success': True, 'message': 'Verified OTP consumed successfully'})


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
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS email_otps (
                email TEXT PRIMARY KEY,
                otp_hash TEXT NOT NULL,
                expires_at INTEGER NOT NULL,
                attempts INTEGER NOT NULL DEFAULT 0,
                verified INTEGER NOT NULL DEFAULT 0,
                last_sent_at INTEGER NOT NULL,
                verified_at INTEGER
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
        'model_path': os.path.join(base_dir, 'models', 'diabetes_xgb.pkl'),
        'features': ["Glucose", "BMI", "Age", "Pregnancies"],
        'model': None,
        'uses_full_pipeline': False,
        'loaded': False
    },
    'heart': {
        'pipeline_artifact_path': os.path.join(base_dir, 'models', 'heart_best_pipeline.joblib'),
        'features': ["age", "sex", "cp", "trestbps", "chol", "fbs", "restecg", "thalach", "exang", "oldpeak", "slope", "ca", "thal"],
        'model': None,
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
            
            # Load scaler if it exists (and if scaler_path is defined in config)
            if 'scaler_path' in config and os.path.exists(config['scaler_path']):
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

# Test endpoints for file upload feature
@app.route('/verify-server-fresh', methods=['GET'])
def verify_fresh():
    """Verify server is using fresh code."""
    return jsonify({"status": "fresh", "timestamp": str(__import__('time').time())})

@app.route('/testupload', methods=['GET', 'POST'])
def test_upload():
    """Simple test endpoint."""
    if request.method == 'GET':
        return jsonify({"message": "Upload endpoint working!"})
    return jsonify({"error": "POST received"}), 400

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
    if model_name == 'heart':
        mapped_inputs = map_to_model_features(inputs)
        inputs = {
            **inputs,
            **{key: value for key, value in mapped_inputs.items() if value is not None}
        }
    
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


# ===== HEALTH PLAN & MEDICATION ENDPOINTS =====

@app.route('/health-plan-medication')
def health_plan_page():
    """Serve the health plan & medication page."""
    return send_from_directory(TEMPLATE_DIR, 'health-plan-medication.html')


@app.route('/api/health-plan/daily', methods=['POST'])
def generate_daily_plan():
    """Generate personalized daily health plan based on risk factors."""
    try:
        user_data = request.get_json() or {}
        
        tasks = []
        diabetes_risk = user_data.get('diabetes_risk', 0)
        heart_risk = user_data.get('heart_risk', 0)
        bmi = user_data.get('bmi')
        
        # Priority tasks based on risk
        if diabetes_risk > 0.5:
            tasks.append({
                'text': 'Check blood glucose levels',
                'priority': 'Priority',
                'icon': 'droplet'
            })
            tasks.append({
                'text': 'Limit sugar intake today',
                'priority': 'Priority',
                'icon': 'ban'
            })
        
        if heart_risk > 0.4:
            tasks.append({
                'text': 'Check blood pressure',
                'priority': 'Priority',
                'icon': 'heartbeat'
            })
            tasks.append({
                'text': 'Avoid high-salt foods',
                'priority': 'Priority',
                'icon': 'ban'
            })
        
        if bmi and (bmi > 25 or bmi < 18.5):
            tasks.append({
                'text': '30+ minutes of physical activity',
                'priority': 'Priority',
                'icon': 'running'
            })
        
        # Always include basic tasks
        if len(tasks) < 3:
            tasks.insert(0, {
                'text': 'Morning walk or light exercise (20-30 min)',
                'priority': 'Priority',
                'icon': 'walking'
            })
        
        tasks.append({
            'text': 'Drink 8 glasses of water',
            'priority': 'Daily',
            'icon': 'tint'
        })
        
        tasks.append({
            'text': 'Light yoga or stretching (15 min)',
            'priority': 'Daily',
            'icon': 'spa'
        })
        
        tasks.append({
            'text': 'Eat 5+ servings of vegetables',
            'priority': 'Priority',
            'icon': 'leaf'
        })
        
        return jsonify({
            'success': True,
            'tasks': tasks,
            'message': 'Daily health plan generated'
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/health-plan/diet', methods=['POST'])
def generate_diet_plan():
    """Generate condition-based diet plan."""
    try:
        user_data = request.get_json() or {}
        
        diabetes_risk = user_data.get('diabetes_risk', 0)
        heart_risk = user_data.get('heart_risk', 0)
        
        plan = {
            'breakfast': [],
            'lunch': [],
            'dinner': [],
            'avoid_foods': []
        }
        
        # Base meal suggestions
        plan['breakfast'] = [
            {'meal': 'Oatmeal with berries & almonds', 'calories': 350},
            {'meal': 'Greek yogurt with granola', 'calories': 300},
            {'meal': 'Whole wheat toast with avocado', 'calories': 280}
        ]
        
        plan['lunch'] = [
            {'meal': 'Grilled chicken with quinoa', 'calories': 450},
            {'meal': 'Mixed green salad with olive oil', 'calories': 200},
            {'meal': 'Lentil soup with whole grain bread', 'calories': 380}
        ]
        
        plan['dinner'] = [
            {'meal': 'Baked salmon with steamed broccoli', 'calories': 400},
            {'meal': 'Brown rice and vegetable stir-fry', 'calories': 350},
            {'meal': 'Lean turkey with roasted vegetables', 'calories': 380}
        ]
        
        # Avoid foods based on conditions
        if diabetes_risk > 0.5:
            plan['avoid_foods'].extend([
                'Sugary drinks',
                'White bread',
                'Processed snacks',
                'High-sugar fruits',
                'Candy and desserts'
            ])
        
        if heart_risk > 0.4:
            plan['avoid_foods'].extend([
                'Saturated fats',
                'Fried foods',
                'Processed meat',
                'High-sodium foods',
                'Butter and creams'
            ])
        
        # Remove duplicates
        plan['avoid_foods'] = list(set(plan['avoid_foods']))
        
        return jsonify({
            'success': True,
            'plan': plan,
            'message': 'Smart diet plan generated'
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/health-plan/reminders', methods=['POST'])
def generate_reminders():
    """Generate smart reminders based on behavior and trends."""
    try:
        user_data = request.get_json() or {}
        
        reminders = []
        
        diabetes_risk = user_data.get('diabetes_risk', 0)
        heart_risk = user_data.get('heart_risk', 0)
        bmi = user_data.get('bmi')
        age = user_data.get('age')
        
        # Risk-based reminders
        if diabetes_risk > 0.6:
            reminders.append({
                'type': 'danger',
                'title': 'High Blood Sugar Risk',
                'text': 'Your diabetes risk is elevated. Monitor glucose levels regularly and maintain a healthy diet.',
                'icon': 'fas fa-exclamation-circle'
            })
        
        if heart_risk > 0.6:
            reminders.append({
                'type': 'danger',
                'title': 'Heart Health Alert',
                'text': 'Your heart disease risk is elevated. Focus on reducing sodium, exercising regularly, and managing stress.',
                'icon': 'fas fa-heart'
            })
        
        if bmi and bmi > 30:
            reminders.append({
                'type': 'warning',
                'title': 'Weight Management Needed',
                'text': 'Your BMI indicates obesity. Consult a nutritionist and increase physical activity.',
                'icon': 'fas fa-weight'
            })
        
        if age and age > 60:
            reminders.append({
                'type': 'info',
                'title': 'Senior Health Check',
                'text': 'Regular health checkups are essential at your age. Schedule annual screenings.',
                'icon': 'fas fa-calendar'
            })
        
        reminders.append({
            'type': 'info',
            'title': 'Weekly Check-in Reminder',
            'text': 'Log your vitals (BP, glucose, weight) this week to track your progress.',
            'icon': 'fas fa-chart-line'
        })
        
        reminders.append({
            'type': 'info',
            'title': 'Medication Time',
            'text': 'Don\'t forget to take your medications on schedule.',
            'icon': 'fas fa-pills'
        })
        
        return jsonify({
            'success': True,
            'reminders': reminders,
            'message': 'Smart reminders generated'
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/medications', methods=['GET', 'POST'])
def manage_medications():
    """Canonical DB-backed medication endpoint."""
    try:
        storage = get_report_storage()

        if request.method == 'GET':
            user_id = request.args.get('user_id')
            if not user_id:
                return jsonify({"error": "user_id parameter is required"}), 400

            medications = storage.get_user_medications(user_id)
            return jsonify({
                'success': True,
                'user_id': user_id,
                'medications': medications,
                'count': len(medications)
            })

        data = request.get_json() or {}
        user_id = data.get('user_id')
        medication_name = data.get('medication_name') or data.get('name')
        dosage = data.get('dosage')
        scheduled_time = data.get('scheduled_time') or data.get('time')

        if not all([user_id, medication_name, dosage, scheduled_time]):
            return jsonify({"error": "user_id, name, dosage, and time are required"}), 400

        med_id = storage.add_medication(
            user_id=user_id,
            medication_name=medication_name,
            dosage=dosage,
            scheduled_time=scheduled_time,
            frequency=data.get('frequency', 'daily'),
            notes=data.get('notes')
        )

        if not med_id:
            return jsonify({"success": False, "error": "Failed to add medication"}), 500

        return jsonify({
            'success': True,
            'medication_id': med_id,
            'message': f'Medication "{medication_name}" added successfully'
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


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
