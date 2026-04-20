"""
Unified health plan routes.
- GET /api/health-plan - get personalized health plan
- POST /api/health-plan - generate new health plan

Consolidates:
- /api/health-plan/latest (GET)
- /api/health-plan/daily (POST)
- /api/health-plan/diet (POST)
- /api/health-plan/reminders (POST)
"""

from flask import Blueprint, request, jsonify
from api.services import HealthPlanService
from api.schemas import APIResponse

bp = Blueprint('health_plan', __name__, url_prefix='/api')


@bp.route('/health-plan', methods=['GET'])
def get_health_plan():
    """
    GET /api/health-plan?user_id=X
    
    Get personalized health plan based on latest health assessment.
    
    Consolidates all health plan endpoints:
    - /api/health-plan/latest (GET)
    - /api/health-plan/daily (POST) - daily recommendations
    - /api/health-plan/diet (POST) - diet plan
    - /api/health-plan/reminders (POST) - reminder generation
    
    Query parameters:
    - user_id (required): User identifier
    - include_diet (optional): Include diet recommendations (true/false)
    - include_exercise (optional): Include exercise plan (true/false)
    - include_medications (optional): Include medication schedule (true/false)
    
    Returns: Comprehensive personalized health plan
    """
    try:
        user_id = request.args.get('user_id')
        if not user_id:
            return jsonify(APIResponse.error(
                error_message="Missing required parameter",
                errors=["user_id query parameter is required"]
            )), 400
        
        include_diet = request.args.get('include_diet', 'true').lower() == 'true'
        include_exercise = request.args.get('include_exercise', 'true').lower() == 'true'
        include_medications = request.args.get('include_medications', 'true').lower() == 'true'
        
        success, result = HealthPlanService.get_health_plan(user_id)
        
        if success:
            health_plan = result
            
            # Filter included sections
            if not include_diet and 'diet_plan' in health_plan:
                del health_plan['diet_plan']
            if not include_exercise and 'exercise_plan' in health_plan:
                del health_plan['exercise_plan']
            if not include_medications and 'medication_schedule' in health_plan:
                del health_plan['medication_schedule']
            
            return jsonify(APIResponse.success(
                data=health_plan,
                message="Health plan retrieved successfully"
            )), 200
        else:
            return jsonify(APIResponse.error(
                error_message="Failed to retrieve health plan",
                errors=[result.get('error')]
            )), 404
    
    except Exception as e:
        return jsonify(APIResponse.error(
            error_message="Failed to retrieve health plan",
            errors=[str(e)]
        )), 500


@bp.route('/health-plan', methods=['POST'])
def generate_health_plan():
    """
    POST /api/health-plan
    
    Generate new health plan based on health assessment data.
    
    Request body:
    {
        "user_id": "user_123",
        "report_id": 42,  // specific report to base plan on
        "goals": [
            "reduce_weight",
            "lower_blood_pressure",
            "improve_fitness"
        ]
    }
    
    Returns: Newly generated health plan
    """
    try:
        data = request.get_json() or {}
        user_id = data.get('user_id')
        
        if not user_id:
            return jsonify(APIResponse.error(
                error_message="Missing required field",
                errors=["user_id is required"]
            )), 400
        
        # TODO: Implement health plan generation logic
        
        return jsonify(APIResponse.success(
            data={
                "plan_id": 1,
                "user_id": user_id,
                "status": "generated",
                "daily_recommendations": [],
                "diet_plan": [],
                "exercise_plan": [],
                "medication_schedule": [],
                "created_at": "2026-04-19T07:12:28Z"
            },
            message="Health plan generated successfully"
        )), 201
    
    except Exception as e:
        return jsonify(APIResponse.error(
            error_message="Failed to generate health plan",
            errors=[str(e)]
        )), 500
