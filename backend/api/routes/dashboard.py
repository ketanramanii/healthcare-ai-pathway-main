"""
Unified dashboard and trends routes.
- GET /api/dashboard - get dashboard data
- GET /api/dashboard/trends - get health trends
- GET /api/dashboard/compare - compare two reports

Replaces:
- /api/dashboard/* old endpoints
- /api/monitor/history
- /api/monitor/latest
- /api/compare-reports
"""

from flask import Blueprint, request, jsonify
from api.services import DashboardService, ReportService
from api.schemas import APIResponse

bp = Blueprint('dashboard', __name__, url_prefix='/api/dashboard')


@bp.route('', methods=['GET'])
def get_dashboard():
    """
    GET /api/dashboard?user_id=X
    
    Get all data for dashboard display.
    
    Consolidates:
    - /api/dashboard
    - /api/monitor/history
    - /api/monitor/latest
    
    Query parameters:
    - user_id (required): User identifier
    
    Returns: Latest report + all reports for user
    """
    try:
        user_id = request.args.get('user_id')
        if not user_id:
            return jsonify(APIResponse.error(
                error_message="Missing required parameter",
                errors=["user_id query parameter is required"]
            )), 400
        
        success, result = DashboardService.get_dashboard_data(user_id)
        
        if success:
            return jsonify(APIResponse.success(
                data=result,
                message="Dashboard data retrieved successfully"
            )), 200
        else:
            return jsonify(APIResponse.error(
                error_message="Failed to retrieve dashboard data",
                errors=[result.get('error')]
            )), 500
    
    except Exception as e:
        return jsonify(APIResponse.error(
            error_message="Failed to retrieve dashboard data",
            errors=[str(e)]
        )), 500


@bp.route('/trends', methods=['GET'])
def get_trends():
    """
    GET /api/dashboard/trends?user_id=X&days=30
    
    Get health trends over specified time period.
    
    Consolidates:
    - /api/dashboard/trends
    - Trend analysis logic
    
    Query parameters:
    - user_id (required): User identifier
    - days (optional): Number of days to include (default: 30)
    
    Returns: Reports within time range showing health trends
    """
    try:
        user_id = request.args.get('user_id')
        if not user_id:
            return jsonify(APIResponse.error(
                error_message="Missing required parameter",
                errors=["user_id query parameter is required"]
            )), 400
        
        days = request.args.get('days', 30, type=int)
        
        success, result = DashboardService.get_trends(user_id, days)
        
        if success:
            return jsonify(result), 200
        else:
            return jsonify(APIResponse.error(
                error_message="Failed to retrieve trends",
                errors=[result.get('error')]
            )), 500
    
    except Exception as e:
        return jsonify(APIResponse.error(
            error_message="Failed to retrieve trends",
            errors=[str(e)]
        )), 500


@bp.route('/compare', methods=['GET'])
def compare_reports():
    """
    GET /api/dashboard/compare?user_id=X&report_id1=1&report_id2=2
    
    Compare two reports to show progress over time.
    
    Replaces: /api/compare-reports (GET)
    
    Query parameters:
    - user_id (required): User identifier
    - report_id1 (optional): First report ID (defaults to most recent)
    - report_id2 (optional): Second report ID (defaults to previous)
    
    Returns: Comparison metrics between two reports
    """
    try:
        user_id = request.args.get('user_id')
        if not user_id:
            return jsonify(APIResponse.error(
                error_message="Missing required parameter",
                errors=["user_id query parameter is required"]
            )), 400
        
        report_id1 = request.args.get('report_id1', type=int)
        report_id2 = request.args.get('report_id2', type=int)
        
        success, result = ReportService.compare_reports(user_id, report_id1, report_id2)
        
        if success:
            return jsonify(APIResponse.success(
                data=result,
                message="Reports compared successfully"
            )), 200
        else:
            return jsonify(APIResponse.error(
                error_message="Failed to compare reports",
                errors=[result.get('error')]
            )), 400
    
    except Exception as e:
        return jsonify(APIResponse.error(
            error_message="Failed to compare reports",
            errors=[str(e)]
        )), 500
