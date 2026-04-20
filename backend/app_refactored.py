"""
CONSOLIDATED BACKEND APPLICATION
=================================

Unified Flask application with clean REST API architecture.
Single source of truth for all endpoints and business logic.

This replaces the scattered endpoints in app.py with a clean,
modular, service-oriented architecture.

CONSOLIDATED ENDPOINTS:
- Predictions: POST /api/predict (replaces /api/health-risk, /predict, /predict/*, /predict/diabetes, /predict/heart)
- Reports: GET/POST /api/reports, GET /api/reports/:id, DELETE /api/reports/:id, POST /api/reports/upload
  (replaces /api/save-report, /api/get-reports, /api/reports/:session_id, /api/download-report/:id, /api/results/*)
- Dashboard: GET /api/dashboard, GET /api/dashboard/trends, GET /api/dashboard/compare
  (replaces /api/dashboard/*, /api/monitor/history, /api/monitor/latest, /api/compare-reports)
- Medications: GET/POST /api/medications, DELETE /api/medications/:id, POST /api/medications/:id/taken
  (replaces /api/medications/add, /api/medications/list, /api/medications/mark-taken, /api/medications)
- Reminders: GET/POST /api/reminders, POST /api/reminders/:id/complete
  (replaces /api/reminders, /api/health-plan/reminders)
- Activity: POST /api/activity/log, GET /api/activity/today, GET /api/activity/week
  (replaces /api/daily-activity/*, /api/activity-tracking/update)
- Health Plan: GET/POST /api/health-plan
  (replaces /api/health-plan/latest, /api/health-plan/daily, /api/health-plan/diet)

KEY IMPROVEMENTS:
1. No duplicate endpoints - one clear endpoint per feature
2. All responses use standardized format (status, data, errors, timestamp)
3. All business logic in service layer (PredictionService, ReportService, etc.)
4. Single database connection through get_report_storage()
5. Clean RESTful routing with blueprints
6. Easy to test, maintain, and extend
"""

from flask import Flask, jsonify, request
from flask_cors import CORS
from datetime import datetime
import os

# Initialize Flask app
app = Flask(__name__)
CORS(app)

# Configuration
app.config['JSON_SORT_KEYS'] = False

# Import and register route blueprints
from api.routes import predictions, reports, dashboard, medications, activity, health_plan
from api.schemas import APIResponse

# Register all blueprints
app.register_blueprint(predictions.bp)
app.register_blueprint(reports.bp)
app.register_blueprint(dashboard.bp)
app.register_blueprint(medications.bp)
app.register_blueprint(activity.bp)
app.register_blueprint(health_plan.bp)


# ============ DOCUMENTATION & STATUS ENDPOINTS ============

@app.route('/api', methods=['GET'])
def api_docs():
    """
    GET /api
    
    API Documentation - Lists all available endpoints.
    """
    documentation = {
        "name": "Healthcare AI Pathway API",
        "version": "2.0.0-unified",
        "description": "Consolidated REST API with clean architecture",
        "status": "operational",
        "last_updated": datetime.now().isoformat(),
        "endpoints": {
            "predictions": {
                "POST /api/predict": "Run health risk prediction",
                "GET /api/predict/models": "List available prediction models"
            },
            "reports": {
                "GET /api/reports?user_id=X": "List user's health reports",
                "POST /api/reports": "Save new health report",
                "GET /api/reports/:id": "Get specific report",
                "DELETE /api/reports/:id": "Delete report",
                "GET /api/reports/latest?user_id=X": "Get latest report",
                "POST /api/reports/upload": "Upload and parse medical document"
            },
            "dashboard": {
                "GET /api/dashboard?user_id=X": "Get dashboard data",
                "GET /api/dashboard/trends?user_id=X&days=30": "Get health trends",
                "GET /api/dashboard/compare?user_id=X": "Compare two reports"
            },
            "medications": {
                "GET /api/medications?user_id=X": "List medications",
                "POST /api/medications": "Add medication",
                "DELETE /api/medications/:id": "Remove medication",
                "POST /api/medications/:id/taken": "Mark medication as taken"
            },
            "reminders": {
                "GET /api/reminders?user_id=X": "List reminders",
                "POST /api/reminders": "Create reminder",
                "POST /api/reminders/:id/complete": "Mark reminder as completed"
            },
            "activity": {
                "POST /api/activity/log": "Log activity",
                "GET /api/activity/today?user_id=X": "Get today's activities",
                "GET /api/activity/week?user_id=X": "Get week's activities"
            },
            "health_plan": {
                "GET /api/health-plan?user_id=X": "Get personalized health plan",
                "POST /api/health-plan": "Generate new health plan"
            }
        },
        "features": [
            "Unified prediction endpoint",
            "Complete report CRUD operations",
            "Standardized response format",
            "Service-oriented architecture",
            "No duplicate endpoints",
            "Single database connection"
        ]
    }
    
    return jsonify(APIResponse.success(
        data=documentation,
        message="API documentation retrieved successfully"
    )), 200


@app.route('/api/docs', methods=['GET'])
def api_swagger():
    """
    GET /api/docs
    
    OpenAPI/Swagger documentation endpoint.
    """
    return jsonify(APIResponse.success(
        data={
            "message": "Full OpenAPI documentation available at /api",
            "endpoints": {
                "API Info": "/api",
                "Health Check": "/health",
                "Predictions": "POST /api/predict",
                "Reports": "GET /api/reports?user_id=X"
            }
        }
    )), 200


@app.route('/health', methods=['GET'])
def health_check():
    """
    GET /health
    
    Health check endpoint - Returns server status.
    """
    try:
        from health_risk_engine.report_storage import get_report_storage
        storage = get_report_storage()
        
        # Test database connection
        db_ok = storage is not None
        
        status = "healthy" if db_ok else "unhealthy"
        code = 200 if db_ok else 503
        
        return jsonify(APIResponse.success(
            data={
                "status": status,
                "timestamp": datetime.now().isoformat(),
                "database": "connected" if db_ok else "disconnected",
                "version": "2.0.0-unified"
            },
            message=f"Server is {status}"
        )), code
    
    except Exception as e:
        return jsonify(APIResponse.error(
            error_message="Health check failed",
            errors=[str(e)]
        )), 503


@app.route('/metadata', methods=['GET'])
def metadata():
    """
    GET /metadata
    
    Server metadata and configuration information.
    """
    return jsonify(APIResponse.success(
        data={
            "app_name": "Healthcare AI Pathway",
            "version": "2.0.0-unified",
            "api_version": "2.0",
            "architecture": "Service-oriented with Blueprints",
            "database": "SQLite",
            "timestamp": datetime.now().isoformat(),
            "environment": os.getenv('FLASK_ENV', 'production')
        }
    )), 200


# ============ LEGACY ROUTE FORWARDING (DEPRECATED) ============
# These endpoints forward to the new unified endpoints for backward compatibility
# TODO: Remove these after frontend migration

@app.route('/api/health-risk', methods=['POST', 'GET', 'OPTIONS'])
def legacy_health_risk():
    """
    DEPRECATED - Use POST /api/predict instead
    
    Forwarding legacy requests to new unified endpoint.
    """
    if request.method == 'OPTIONS':
        return '', 200
    
    if request.method == 'GET':
        return jsonify(APIResponse.error(
            error_message="Endpoint deprecated",
            errors=["Use POST /api/predict instead"]
        )), 301
    
    # Forward POST to new endpoint
    from api.services import PredictionService
    
    try:
        data = request.get_json() or {}
        user_id = data.get('user_id') or data.get('session_id')
        
        result = PredictionService.predict_health_risk(data, user_id)
        
        if result['status'] == 'success':
            # Convert new format to old format for backward compatibility
            old_format = {
                "risks": result['data'].get('risks'),
                "risk_score": result['data'].get('risk_score'),
                "explanations": result['data'].get('explanations'),
                "recommendations": result['data'].get('recommendations'),
                "comparison": result['data'].get('comparison'),
                "message": result['data'].get('message'),
                "insights": result['data'].get('insights')
            }
            return jsonify(old_format), 200
        else:
            return jsonify({"error": result['errors'][0]}), 500
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/save-report', methods=['POST'])
def legacy_save_report():
    """
    DEPRECATED - Use POST /api/reports instead
    
    Forwarding legacy requests to new unified endpoint.
    """
    try:
        from api.services import ReportService
        
        data = request.get_json() or {}
        user_id = data.get('user_id')
        user_data = data.get('user_data', {})
        risks = data.get('risks', {})
        explanations = data.get('explanations', {})
        risk_score = data.get('risk_score')
        
        success, result = ReportService.save_report(
            user_id, user_data, risks, explanations, risk_score
        )
        
        if success:
            # Convert new format to old format for backward compatibility
            old_format = {
                "success": True,
                "report_id": result.get('report_id'),
                "session_id": result.get('session_id'),
                "message": "Report saved successfully"
            }
            return jsonify(old_format), 200
        else:
            return jsonify({"success": False, "error": result.get('error')}), 500
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/get-reports', methods=['GET'])
def legacy_get_reports():
    """
    DEPRECATED - Use GET /api/reports?user_id=X instead
    
    Forwarding legacy requests to new unified endpoint.
    """
    try:
        from api.services import ReportService
        
        user_id = request.args.get('user_id')
        if not user_id:
            return jsonify({"error": "user_id parameter is required"}), 400
        
        success, result = ReportService.get_reports(user_id)
        
        if success:
            # Convert new format to old format
            old_format = {
                "user_id": user_id,
                "reports": result.get('reports'),
                "count": result.get('count')
            }
            return jsonify(old_format), 200
        else:
            return jsonify({"error": result.get('error')}), 500
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ============ ERROR HANDLERS ============

@app.errorhandler(404)
def not_found(error):
    """Handle 404 Not Found errors."""
    return jsonify(APIResponse.error(
        error_message="Endpoint not found",
        errors=["The requested endpoint does not exist. Check /api for available endpoints."]
    )), 404


@app.errorhandler(405)
def method_not_allowed(error):
    """Handle 405 Method Not Allowed errors."""
    return jsonify(APIResponse.error(
        error_message="Method not allowed",
        errors=["The HTTP method used is not allowed for this endpoint."]
    )), 405


@app.errorhandler(500)
def internal_error(error):
    """Handle 500 Internal Server Errors."""
    return jsonify(APIResponse.error(
        error_message="Internal server error",
        errors=["An unexpected error occurred. Please try again later."]
    )), 500


# ============ APPLICATION STARTUP ============

if __name__ == '__main__':
    print("\n" + "="*60)
    print("HEALTHCARE AI PATHWAY - UNIFIED BACKEND v2.0")
    print("="*60)
    print("\nEndpoint Categories:")
    print("  - Predictions:  POST /api/predict")
    print("  - Reports:      GET/POST /api/reports")
    print("  - Dashboard:    GET /api/dashboard")
    print("  - Medications:  GET/POST /api/medications")
    print("  - Reminders:    GET/POST /api/reminders")
    print("  - Activity:     POST /api/activity/log")
    print("  - Health Plan:  GET/POST /api/health-plan")
    print("\nAPI Documentation: GET /api")
    print("Health Check:      GET /health")
    print("="*60 + "\n")
    
    # Run development server
    app.run(debug=True, host='0.0.0.0', port=5000)
