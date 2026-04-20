"""
Standardized API response schemas ensuring consistent JSON format across all endpoints.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional


class APIResponse:
    """Wrapper for standardized API responses."""
    
    @staticmethod
    def success(data: Any = None, message: str = "", metadata: Dict = None) -> Dict:
        """
        Success response format.
        
        Example:
            {
                "status": "success",
                "message": "Operation completed",
                "data": {...},
                "timestamp": "2026-04-19T07:12:28Z",
                "metadata": {...}
            }
        """
        return {
            "status": "success",
            "message": message or "Operation completed successfully",
            "data": data,
            "timestamp": datetime.now().isoformat() + "Z",
            "metadata": metadata or {}
        }
    
    @staticmethod
    def error(error_message: str = "", errors: List[str] = None, status_code: int = 500) -> Dict:
        """
        Error response format.
        
        Example:
            {
                "status": "error",
                "message": "Operation failed",
                "errors": ["Validation failed", "User not found"],
                "timestamp": "2026-04-19T07:12:28Z"
            }
        """
        return {
            "status": "error",
            "message": error_message or "An error occurred",
            "errors": errors or [],
            "timestamp": datetime.now().isoformat() + "Z"
        }
    
    @staticmethod
    def partial(data: Any = None, errors: List[str] = None, message: str = "") -> Dict:
        """
        Partial success response (some operations succeeded, some failed).
        """
        return {
            "status": "partial",
            "message": message or "Operation partially completed",
            "data": data,
            "errors": errors or [],
            "timestamp": datetime.now().isoformat() + "Z"
        }


# Serialization helpers for specific entity types
class HealthReportSchema:
    """Serialize health reports to standardized format."""
    
    @staticmethod
    def serialize(report: Dict) -> Dict:
        """Convert database report to API response format."""
        return {
            "report_id": report.get('id'),
            "user_id": report.get('user_id'),
            "session_id": report.get('session_id'),
            "created_at": report.get('created_at'),
            "health_metrics": {
                "heart_risk": report.get('heart_risk'),
                "diabetes_risk": report.get('diabetes_risk'),
                "overall_risk": report.get('overall_risk'),
                "risk_score": report.get('risk_score'),
                "confidence": report.get('confidence')
            },
            "user_data": {
                "glucose": report.get('user_glucose'),
                "blood_pressure": report.get('user_bp'),
                "bmi": report.get('user_bmi'),
                "age": report.get('user_age'),
                "gender": report.get('user_gender')
            },
            "risk_factors": report.get('risk_factors'),
            "specialists": report.get('specialists'),
            "explanations": report.get('explanations')
        }


class DashboardDataSchema:
    """Serialize dashboard data."""
    
    @staticmethod
    def serialize(dashboard_data: Dict) -> Dict:
        """Convert dashboard data to API response format."""
        reports = dashboard_data.get('reports', [])
        serialized_reports = [HealthReportSchema.serialize(r) for r in reports]
        
        return {
            "user_id": dashboard_data.get('user_id'),
            "total_reports": dashboard_data.get('total_reports'),
            "latest_report": HealthReportSchema.serialize(dashboard_data.get('latest_report')) if dashboard_data.get('latest_report') else None,
            "reports": serialized_reports,
            "created_at": dashboard_data.get('created_at')
        }


class MedicationSchema:
    """Serialize medications."""
    
    @staticmethod
    def serialize(medication: Dict) -> Dict:
        return {
            "medication_id": medication.get('id'),
            "user_id": medication.get('user_id'),
            "name": medication.get('name'),
            "dosage": medication.get('dosage'),
            "frequency": medication.get('frequency'),
            "prescribed_date": medication.get('prescribed_date'),
            "is_active": medication.get('is_active', True)
        }


class ReminderSchema:
    """Serialize reminders."""
    
    @staticmethod
    def serialize(reminder: Dict) -> Dict:
        return {
            "reminder_id": reminder.get('id'),
            "user_id": reminder.get('user_id'),
            "type": reminder.get('type'),  # medication, appointment, test, etc.
            "message": reminder.get('message'),
            "scheduled_time": reminder.get('scheduled_time'),
            "is_completed": reminder.get('is_completed', False),
            "created_at": reminder.get('created_at')
        }


class ActivitySchema:
    """Serialize activity logs."""
    
    @staticmethod
    def serialize(activity: Dict) -> Dict:
        return {
            "activity_id": activity.get('id'),
            "user_id": activity.get('user_id'),
            "type": activity.get('type'),  # exercise, meal, sleep, etc.
            "duration": activity.get('duration'),
            "calories": activity.get('calories'),
            "intensity": activity.get('intensity'),  # low, medium, high
            "logged_at": activity.get('logged_at'),
            "notes": activity.get('notes')
        }


class HealthPlanSchema:
    """Serialize health plans."""
    
    @staticmethod
    def serialize(health_plan: Dict) -> Dict:
        return {
            "plan_id": health_plan.get('id'),
            "user_id": health_plan.get('user_id'),
            "based_on_report_id": health_plan.get('based_on_report_id'),
            "daily_recommendations": health_plan.get('daily_recommendations', []),
            "diet_plan": health_plan.get('diet_plan', []),
            "exercise_plan": health_plan.get('exercise_plan', []),
            "medication_schedule": health_plan.get('medication_schedule', []),
            "created_at": health_plan.get('created_at'),
            "updated_at": health_plan.get('updated_at')
        }


# Response wrappers for common patterns

def list_response(items: List[Dict], total: int = None, limit: int = None, offset: int = 0) -> Dict:
    """Format list response with pagination metadata."""
    return {
        "items": items,
        "count": len(items),
        "total": total or len(items),
        "limit": limit,
        "offset": offset
    }


def not_found_response(resource_name: str) -> Dict:
    """Standard "not found" response."""
    return APIResponse.error(
        error_message=f"{resource_name} not found",
        errors=[f"The requested {resource_name} does not exist"],
        status_code=404
    )


def validation_error_response(errors: List[str]) -> Dict:
    """Standard validation error response."""
    return APIResponse.error(
        error_message="Validation failed",
        errors=errors,
        status_code=400
    )


def unauthorized_response() -> Dict:
    """Standard unauthorized response."""
    return APIResponse.error(
        error_message="Unauthorized",
        errors=["Authentication required or invalid credentials"],
        status_code=401
    )


def forbidden_response() -> Dict:
    """Standard forbidden response."""
    return APIResponse.error(
        error_message="Forbidden",
        errors=["You do not have permission to access this resource"],
        status_code=403
    )
