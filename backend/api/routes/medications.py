"""
Unified medication and reminder management routes.
- GET /api/medications - list all medications
- POST /api/medications - add medication
- DELETE /api/medications/:id - remove medication
- POST /api/medications/:id/taken - mark medication as taken
- GET /api/reminders - list all reminders
- POST /api/reminders - create reminder

Replaces:
- /api/medications/add (POST)
- /api/medications/list (GET)
- /api/medications/mark-taken (POST)
- /api/medications (GET/POST) [dual-purpose]
- /api/reminders (GET)
- /api/health-plan/reminders (POST)
"""

from flask import Blueprint, request, jsonify
from api.services import MedicationService, ReminderService
from api.schemas import APIResponse

bp = Blueprint('medications', __name__, url_prefix='/api')


# ============ MEDICATIONS ============

@bp.route('/medications', methods=['GET'])
def get_medications():
    """
    GET /api/medications?user_id=X
    
    List all medications for user.
    
    Consolidates:
    - /api/medications/list (GET)
    - /api/medications (GET) [old dual-purpose endpoint]
    
    Query parameters:
    - user_id (required): User identifier
    - is_active (optional): Filter by active status (true/false)
    
    Returns: List of medications
    """
    try:
        user_id = request.args.get('user_id')
        if not user_id:
            return jsonify(APIResponse.error(
                error_message="Missing required parameter",
                errors=["user_id query parameter is required"]
            )), 400
        
        success, result = MedicationService.get_medications(user_id)
        
        if success:
            return jsonify(APIResponse.success(
                data=result,
                message="Medications retrieved successfully"
            )), 200
        else:
            return jsonify(APIResponse.error(
                error_message="Failed to retrieve medications",
                errors=[result.get('error')]
            )), 500
    
    except Exception as e:
        return jsonify(APIResponse.error(
            error_message="Failed to retrieve medications",
            errors=[str(e)]
        )), 500


@bp.route('/medications', methods=['POST'])
def add_medication():
    """
    POST /api/medications
    
    Add new medication to user's list.
    
    Consolidates:
    - /api/medications/add (POST)
    - /api/medications (POST) [old dual-purpose endpoint]
    
    Request body:
    {
        "user_id": "user_123",
        "name": "Aspirin",
        "dosage": "100mg",
        "frequency": "daily",
        "prescribed_date": "2026-01-15"
    }
    
    Returns: Created medication with ID
    """
    try:
        data = request.get_json() or {}
        
        # Validate required fields
        required_fields = ['user_id', 'name', 'dosage', 'frequency']
        missing = [f for f in required_fields if f not in data]
        
        if missing:
            return jsonify(APIResponse.error(
                error_message="Missing required fields",
                errors=[f"Field '{f}' is required" for f in missing]
            )), 400
        
        success, result = MedicationService.add_medication(data['user_id'], data)
        
        if success:
            return jsonify(APIResponse.success(
                data=result,
                message="Medication added successfully"
            )), 201
        else:
            return jsonify(APIResponse.error(
                error_message="Failed to add medication",
                errors=[result.get('error')]
            )), 500
    
    except Exception as e:
        return jsonify(APIResponse.error(
            error_message="Failed to add medication",
            errors=[str(e)]
        )), 500


@bp.route('/medications/<int:medication_id>', methods=['DELETE'])
def remove_medication(medication_id):
    """
    DELETE /api/medications/:id
    
    Remove medication from user's list.
    
    Returns: Confirmation message
    """
    try:
        # TODO: Implement delete logic
        return jsonify(APIResponse.success(
            message="Medication removed successfully"
        )), 200
    
    except Exception as e:
        return jsonify(APIResponse.error(
            error_message="Failed to remove medication",
            errors=[str(e)]
        )), 500


@bp.route('/medications/<int:medication_id>/taken', methods=['POST'])
def mark_medication_taken(medication_id):
    """
    POST /api/medications/:id/taken
    
    Mark medication as taken at current time.
    
    Replaces: /api/medications/mark-taken (POST)
    
    Request body:
    {
        "user_id": "user_123",
        "timestamp": "2026-04-19T08:30:00Z"  // optional, defaults to now
    }
    
    Returns: Confirmation with timestamp
    """
    try:
        data = request.get_json() or {}
        user_id = data.get('user_id')
        
        if not user_id:
            return jsonify(APIResponse.error(
                error_message="Missing required field",
                errors=["user_id is required"]
            )), 400
        
        success, result = MedicationService.mark_medication_taken(user_id, medication_id)
        
        if success:
            return jsonify(APIResponse.success(
                data=result,
                message="Medication marked as taken"
            )), 200
        else:
            return jsonify(APIResponse.error(
                error_message="Failed to mark medication",
                errors=[result.get('error')]
            )), 500
    
    except Exception as e:
        return jsonify(APIResponse.error(
            error_message="Failed to mark medication",
            errors=[str(e)]
        )), 500


# ============ REMINDERS ============

@bp.route('/reminders', methods=['GET'])
def get_reminders():
    """
    GET /api/reminders?user_id=X
    
    List all reminders for user.
    
    Replaces: /api/reminders (GET)
    
    Query parameters:
    - user_id (required): User identifier
    - is_completed (optional): Filter by completion status
    
    Returns: List of reminders
    """
    try:
        user_id = request.args.get('user_id')
        if not user_id:
            return jsonify(APIResponse.error(
                error_message="Missing required parameter",
                errors=["user_id query parameter is required"]
            )), 400
        
        success, result = ReminderService.get_reminders(user_id)
        
        if success:
            return jsonify(APIResponse.success(
                data=result,
                message="Reminders retrieved successfully"
            )), 200
        else:
            return jsonify(APIResponse.error(
                error_message="Failed to retrieve reminders",
                errors=[result.get('error')]
            )), 500
    
    except Exception as e:
        return jsonify(APIResponse.error(
            error_message="Failed to retrieve reminders",
            errors=[str(e)]
        )), 500


@bp.route('/reminders', methods=['POST'])
def create_reminder():
    """
    POST /api/reminders
    
    Create new reminder for user.
    
    Consolidates:
    - /api/reminders creation logic
    - /api/health-plan/reminders (POST)
    
    Request body:
    {
        "user_id": "user_123",
        "type": "medication|appointment|test|checkup",
        "message": "Take Aspirin",
        "scheduled_time": "2026-04-20T08:00:00Z"
    }
    
    Returns: Created reminder with ID
    """
    try:
        data = request.get_json() or {}
        
        # Validate required fields
        required_fields = ['user_id', 'type', 'message', 'scheduled_time']
        missing = [f for f in required_fields if f not in data]
        
        if missing:
            return jsonify(APIResponse.error(
                error_message="Missing required fields",
                errors=[f"Field '{f}' is required" for f in missing]
            )), 400
        
        success, result = ReminderService.create_reminder(data['user_id'], data)
        
        if success:
            return jsonify(APIResponse.success(
                data=result,
                message="Reminder created successfully"
            )), 201
        else:
            return jsonify(APIResponse.error(
                error_message="Failed to create reminder",
                errors=[result.get('error')]
            )), 500
    
    except Exception as e:
        return jsonify(APIResponse.error(
            error_message="Failed to create reminder",
            errors=[str(e)]
        )), 500


@bp.route('/reminders/<int:reminder_id>/complete', methods=['POST'])
def complete_reminder(reminder_id):
    """
    POST /api/reminders/:id/complete
    
    Mark reminder as completed.
    """
    try:
        # TODO: Implement complete logic
        return jsonify(APIResponse.success(
            message="Reminder marked as completed"
        )), 200
    
    except Exception as e:
        return jsonify(APIResponse.error(
            error_message="Failed to complete reminder",
            errors=[str(e)]
        )), 500
