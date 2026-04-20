"""
Unified prediction routes consolidating all /predict endpoints.
- /api/predict (POST) - unified prediction endpoint
Replaces: /api/health-risk, /predict, /predict/diabetes, /predict/heart
"""

from flask import Blueprint, request, jsonify
from api.services import PredictionService
from api.schemas import APIResponse

bp = Blueprint('predictions', __name__, url_prefix='/api')


@bp.route('/predict', methods=['POST'])
def predict():
    """
    Unified health risk prediction endpoint.
    
    Consolidates all prediction endpoints:
    - /api/health-risk (POST) - unified prediction
    - /predict (POST) - alternative endpoint
    - /predict/diabetes (POST) - diabetes specific
    - /predict/heart (POST) - heart disease specific
    
    Request body:
    {
        "user_id": "optional_user_id",
        "glucose": 120,
        "blood_pressure": "130/80",
        "bmi": 28,
        ... other health metrics
    }
    
    Returns standardized response with risks, explanations, recommendations.
    """
    try:
        data = request.get_json() or {}
        
        # Validate request
        if not data:
            return jsonify(APIResponse.error(
                error_message="Request body is required",
                errors=["Send health metrics as JSON"]
            )), 400
        
        user_id = data.get('user_id')
        
        # Run unified prediction service
        result = PredictionService.predict_health_risk(data, user_id)
        
        if result['status'] == 'success':
            return jsonify(result), 200
        else:
            return jsonify(result), 500
    
    except Exception as e:
        return jsonify(APIResponse.error(
            error_message="Prediction failed",
            errors=[str(e)]
        )), 500


@bp.route('/predict', methods=['GET'])
def predict_info():
    """
    GET /api/predict - API information endpoint.
    """
    return jsonify(APIResponse.success(
        data={
            "endpoint": "POST /api/predict",
            "description": "Unified health risk prediction",
            "methods": ["POST"],
            "required_fields": ["health metrics"],
            "optional_fields": ["user_id"]
        },
        message="Use POST to submit health metrics for prediction"
    )), 200


@bp.route('/predict/models', methods=['GET'])
def predict_models():
    """
    GET /api/predict/models - List available prediction models.
    """
    return jsonify(APIResponse.success(
        data={
            "models": [
                {
                    "id": "heart_risk",
                    "name": "Heart Disease Risk",
                    "version": "1.0"
                },
                {
                    "id": "diabetes_risk",
                    "name": "Diabetes Risk",
                    "version": "1.0"
                }
            ]
        },
        message="Available prediction models"
    )), 200
