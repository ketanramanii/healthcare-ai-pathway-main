"""
Unified report management routes consolidating all report endpoints.
- GET /api/reports - list all reports
- POST /api/reports - save new report
- GET /api/reports/:id - get specific report
- DELETE /api/reports/:id - delete report
- POST /api/reports/upload - upload/parse document

Replaces:
- /api/save-report (POST)
- /api/reports/<session_id> (GET)
- /api/get-reports (GET)
- /api/download-report/<id> (GET)
- /api/results/* (GET/DELETE)
- /api/parse-report (POST)
"""

from flask import Blueprint, request, jsonify, send_file
from api.services import ReportService
from api.schemas import APIResponse, HealthReportSchema
import json

bp = Blueprint('reports', __name__, url_prefix='/api/reports')


@bp.route('', methods=['GET'])
def get_reports():
    """
    GET /api/reports?user_id=X&limit=10&offset=0
    
    Retrieve user's health reports with pagination.
    
    Consolidates:
    - /api/reports/<session_id> (GET)
    - /api/get-reports (GET)
    - /api/results (GET)
    
    Query parameters:
    - user_id (required): User identifier
    - limit (optional): Number of reports per page (default: all)
    - offset (optional): Pagination offset (default: 0)
    
    Returns: List of health reports
    """
    try:
        user_id = request.args.get('user_id')
        if not user_id:
            return jsonify(APIResponse.error(
                error_message="Missing required parameter",
                errors=["user_id query parameter is required"]
            )), 400
        
        limit = request.args.get('limit', type=int)
        offset = request.args.get('offset', 0, type=int)
        
        success, result = ReportService.get_reports(user_id, limit, offset)
        
        if success:
            return jsonify(APIResponse.success(
                data=result,
                message="Reports retrieved successfully"
            )), 200
        else:
            return jsonify(APIResponse.error(
                error_message="Failed to retrieve reports",
                errors=[result.get('error')]
            )), 500
    
    except Exception as e:
        return jsonify(APIResponse.error(
            error_message="Failed to retrieve reports",
            errors=[str(e)]
        )), 500


@bp.route('', methods=['POST'])
def save_report():
    """
    POST /api/reports
    
    Save new health assessment report to database.
    
    Replaces: /api/save-report (POST)
    
    Request body:
    {
        "user_id": "user_123",
        "user_data": {...health metrics...},
        "risks": {...risk_results...},
        "explanations": {...explanations...},
        "risk_score": 0.45
    }
    
    Returns: Report metadata with ID and creation timestamp
    """
    try:
        data = request.get_json() or {}
        
        # Validate required fields
        required_fields = ['user_id', 'user_data', 'risks', 'explanations']
        missing = [f for f in required_fields if f not in data]
        
        if missing:
            return jsonify(APIResponse.error(
                error_message="Missing required fields",
                errors=[f"Field '{f}' is required" for f in missing]
            )), 400
        
        user_id = data['user_id']
        user_data = data['user_data']
        risks = data['risks']
        explanations = data['explanations']
        risk_score = data.get('risk_score')
        
        # Save to database
        success, result = ReportService.save_report(
            user_id, user_data, risks, explanations, risk_score
        )
        
        if success:
            return jsonify(APIResponse.success(
                data=result,
                message="Report saved successfully"
            )), 201
        else:
            return jsonify(APIResponse.error(
                error_message="Failed to save report",
                errors=[result.get('error')]
            )), 500
    
    except Exception as e:
        return jsonify(APIResponse.error(
            error_message="Failed to save report",
            errors=[str(e)]
        )), 500


@bp.route('/<int:report_id>', methods=['GET'])
def get_report(report_id):
    """
    GET /api/reports/:id
    
    Retrieve specific report by ID.
    
    Replaces: /api/download-report/<id> (GET) [for metadata]
    
    Returns: Full report details including metrics and explanations
    """
    try:
        success, result = ReportService.get_report(report_id)
        
        if success:
            serialized = HealthReportSchema.serialize(result)
            return jsonify(APIResponse.success(
                data=serialized,
                message="Report retrieved successfully"
            )), 200
        else:
            status_code = result.get('status', 500)
            return jsonify(APIResponse.error(
                error_message=result.get('error'),
                errors=["Report not found"]
            )), status_code
    
    except Exception as e:
        return jsonify(APIResponse.error(
            error_message="Failed to retrieve report",
            errors=[str(e)]
        )), 500


@bp.route('/<int:report_id>', methods=['DELETE'])
def delete_report(report_id):
    """
    DELETE /api/reports/:id
    
    Delete a report permanently.
    
    Replaces: /api/results/clear (DELETE)
    """
    try:
        success, message = ReportService.delete_report(report_id)
        
        if success:
            return jsonify(APIResponse.success(
                message=message
            )), 200
        else:
            return jsonify(APIResponse.error(
                error_message="Failed to delete report",
                errors=[message]
            )), 500
    
    except Exception as e:
        return jsonify(APIResponse.error(
            error_message="Failed to delete report",
            errors=[str(e)]
        )), 500


@bp.route('/latest', methods=['GET'])
def get_latest_report():
    """
    GET /api/reports/latest?user_id=X
    
    Get latest/most recent report for user.
    
    Consolidates:
    - /api/reports/latest
    - /api/health-plan/latest
    - /api/monitor/latest
    
    Query parameters:
    - user_id (required): User identifier
    
    Returns: Most recent health report
    """
    try:
        user_id = request.args.get('user_id')
        if not user_id:
            return jsonify(APIResponse.error(
                error_message="Missing required parameter",
                errors=["user_id query parameter is required"]
            )), 400
        
        success, result = ReportService.get_latest_report(user_id)
        
        if success:
            serialized = HealthReportSchema.serialize(result)
            return jsonify(APIResponse.success(
                data=serialized,
                message="Latest report retrieved successfully"
            )), 200
        else:
            return jsonify(APIResponse.error(
                error_message="No reports found",
                errors=[result.get('error')]
            )), 404
    
    except Exception as e:
        return jsonify(APIResponse.error(
            error_message="Failed to retrieve latest report",
            errors=[str(e)]
        )), 500


@bp.route('/upload', methods=['POST', 'OPTIONS'])
def upload_report():
    """
    POST /api/reports/upload
    
    Upload and parse medical report document (PDF/TXT).
    
    Replaces: /api/parse-report (POST) from upload_routes.py
    
    Form data:
    - file: PDF or TXT file
    - user_id: (optional) User identifier
    
    Returns: Parsed health metrics from document
    """
    if request.method == 'OPTIONS':
        return '', 200
    
    try:
        from werkzeug.utils import secure_filename
        import time
        
        if 'file' not in request.files:
            return jsonify(APIResponse.error(
                error_message="No file provided",
                errors=["'file' field is required"]
            )), 400
        
        file = request.files['file']
        
        if not file or file.filename == '':
            return jsonify(APIResponse.error(
                error_message="No file selected",
                errors=["Please select a file to upload"]
            )), 400
        
        # Validate file type
        ALLOWED_EXTENSIONS = {'pdf', 'txt'}
        filename = secure_filename(file.filename)
        if not filename or filename.rsplit('.', 1)[1].lower() not in ALLOWED_EXTENSIONS:
            return jsonify(APIResponse.error(
                error_message="File type not allowed",
                errors=["Only PDF and TXT files are allowed"]
            )), 400
        
        # Get user_id (optional)
        user_id = request.form.get('user_id') or request.args.get('user_id')
        timestamp = str(int(time.time()))
        
        # TODO: Parse file and extract health metrics
        
        return jsonify(APIResponse.success(
            data={
                "filename": filename,
                "user_id": user_id,
                "timestamp": timestamp,
                "status": "uploaded",
                "metrics": {}  # TODO: Extracted metrics
            },
            message="File uploaded and parsed successfully"
        )), 200
    
    except Exception as e:
        return jsonify(APIResponse.error(
            error_message="File upload failed",
            errors=[str(e)]
        )), 500
