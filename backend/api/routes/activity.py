"""
Unified activity tracking routes.
- POST /api/activity/log - log new activity
- GET /api/activity/today - get today's activities
- GET /api/activity/week - get week's activities

Replaces:
- /api/daily-activity/log (POST)
- /api/daily-activity/today (GET)
- /api/daily-activity/week (GET)
- /api/activity-tracking/update (POST)
"""

from flask import Blueprint, request, jsonify
from api.services import ActivityService
from api.schemas import APIResponse

bp = Blueprint('activity', __name__, url_prefix='/api/activity')


@bp.route('/log', methods=['POST'])
def log_activity():
    """
    POST /api/activity/log
    
    Log physical activity or health metric.
    
    Consolidates:
    - /api/daily-activity/log (POST)
    - /api/activity-tracking/update (POST)
    
    Request body:
    {
        "user_id": "user_123",
        "type": "exercise|meal|sleep|water",
        "duration": 30,  // minutes
        "calories": 250,
        "intensity": "high",  // low/medium/high
        "notes": "Morning run"
    }
    
    Returns: Created activity log with ID
    """
    try:
        data = request.get_json() or {}
        
        # Validate required fields
        required_fields = ['user_id', 'type']
        missing = [f for f in required_fields if f not in data]
        
        if missing:
            return jsonify(APIResponse.error(
                error_message="Missing required fields",
                errors=[f"Field '{f}' is required" for f in missing]
            )), 400
        
        success, result = ActivityService.log_activity(data['user_id'], data)
        
        if success:
            return jsonify(APIResponse.success(
                data=result,
                message="Activity logged successfully"
            )), 201
        else:
            return jsonify(APIResponse.error(
                error_message="Failed to log activity",
                errors=[result.get('error')]
            )), 500
    
    except Exception as e:
        return jsonify(APIResponse.error(
            error_message="Failed to log activity",
            errors=[str(e)]
        )), 500


@bp.route('/today', methods=['GET'])
def get_today_activity():
    """
    GET /api/activity/today?user_id=X&date=2026-04-19
    
    Get activities logged for specific day.
    
    Replaces: /api/daily-activity/today (GET)
    
    Query parameters:
    - user_id (required): User identifier
    - date (optional): Date in YYYY-MM-DD format (defaults to today)
    
    Returns: Activities logged on the day
    """
    try:
        user_id = request.args.get('user_id')
        if not user_id:
            return jsonify(APIResponse.error(
                error_message="Missing required parameter",
                errors=["user_id query parameter is required"]
            )), 400
        
        date = request.args.get('date')
        
        success, result = ActivityService.get_daily_activity(user_id, date)
        
        if success:
            return jsonify(APIResponse.success(
                data=result,
                message="Daily activities retrieved successfully"
            )), 200
        else:
            return jsonify(APIResponse.error(
                error_message="Failed to retrieve activities",
                errors=[result.get('error')]
            )), 500
    
    except Exception as e:
        return jsonify(APIResponse.error(
            error_message="Failed to retrieve activities",
            errors=[str(e)]
        )), 500


@bp.route('/week', methods=['GET'])
def get_weekly_activity():
    """
    GET /api/activity/week?user_id=X
    
    Get activities logged for past 7 days.
    
    Replaces: /api/daily-activity/week (GET)
    
    Query parameters:
    - user_id (required): User identifier
    
    Returns: Activities logged in past week
    """
    try:
        user_id = request.args.get('user_id')
        if not user_id:
            return jsonify(APIResponse.error(
                error_message="Missing required parameter",
                errors=["user_id query parameter is required"]
            )), 400
        
        success, result = ActivityService.get_weekly_activity(user_id)
        
        if success:
            return jsonify(APIResponse.success(
                data=result,
                message="Weekly activities retrieved successfully"
            )), 200
        else:
            return jsonify(APIResponse.error(
                error_message="Failed to retrieve activities",
                errors=[result.get('error')]
            )), 500
    
    except Exception as e:
        return jsonify(APIResponse.error(
            error_message="Failed to retrieve activities",
            errors=[str(e)]
        )), 500
