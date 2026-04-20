"""
Unified backend services layer consolidating all business logic.
Single source of truth for predictions, reports, health plans, and activity tracking.
"""

import json
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple
from health_risk_engine.report_storage import get_report_storage
from health_risk_engine.engine import calculate_health_risk
from health_risk_engine.explanation import explain_risk
from health_risk_engine.pdf_parser import map_to_model_features
import numpy as np


class PredictionService:
    """Unified prediction service - consolidates all /predict endpoints."""
    
    @staticmethod
    def predict_health_risk(user_data: Dict[str, Any], user_id: str = None) -> Dict[str, Any]:
        """
        Run unified health risk prediction combining all models.
        
        Consolidates logic from:
        - /api/health-risk
        - /predict
        - /predict/diabetes
        - /predict/heart
        
        Returns standardized response with risks, explanations, and comparison.
        """
        try:
            mapped_features = map_to_model_features(user_data)
            prediction_data = {
                **user_data,
                **{key: value for key, value in mapped_features.items() if value is not None}
            }

            # Calculate health risk using unified engine
            risk_results = calculate_health_risk(prediction_data)
            explanations = explain_risk(risk_results, prediction_data)
            
            # Compute aggregate risk score
            risk_score = PredictionService._compute_risk_score(risk_results)
            recommendations = PredictionService._build_recommendations(risk_results)
            
            # Get comparison with previous report if user_id available
            comparison = None
            insights = []
            message = None
            
            if user_id:
                storage = get_report_storage()
                previous_report = storage.get_last_report(user_id)
                comparison = PredictionService._compare_with_previous(previous_report, prediction_data, risk_score)
                insights = PredictionService._generate_insights(risk_results, prediction_data, previous_report)
                message = "Comparing with your previous assessment..." if comparison else \
                         "This is your first report. Future reports will show trends."
            else:
                insights = PredictionService._generate_insights(risk_results, prediction_data, None)
                message = "Health tracking started. Future reports will show trends."
            
            return {
                "status": "success",
                "data": {
                    "risks": risk_results,
                    "risk_score": risk_score,
                    "explanations": explanations,
                    "recommendations": recommendations,
                    "comparison": comparison,
                    "message": message,
                    "insights": insights
                }
            }
        except Exception as e:
            return {
                "status": "error",
                "errors": [str(e)],
                "data": None
            }
    
    @staticmethod
    def _compute_risk_score(risk_results: Dict) -> Optional[float]:
        """Compute single numeric risk score (0-1) from all available risks."""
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
    
    @staticmethod
    def _parse_numeric(value) -> Optional[float]:
        """Parse numeric value from string or number."""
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
    
    @staticmethod
    def _compare_with_previous(last_report: Optional[Dict], user_data: Dict, risk_score: Optional[float]) -> Optional[Dict]:
        """Compare current report with previous values."""
        if not last_report:
            return None
        
        current_glucose = PredictionService._parse_numeric(user_data.get('glucose'))
        current_bp = PredictionService._parse_numeric(user_data.get('bp') or user_data.get('blood_pressure'))
        current_bmi = PredictionService._parse_numeric(user_data.get('bmi'))
        
        prev_risk_score = PredictionService._parse_numeric(last_report.get('risk_score'))
        prev_glucose = PredictionService._parse_numeric(last_report.get('user_glucose'))
        prev_bp = PredictionService._parse_numeric(last_report.get('user_bp'))
        prev_bmi = PredictionService._parse_numeric(last_report.get('user_bmi'))
        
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
        
        return comparison if comparison else None
    
    @staticmethod
    def _build_recommendations(risk_results: Dict) -> List[str]:
        """Generate lifestyle recommendations based on risk levels."""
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
    
    @staticmethod
    def _generate_insights(risk_results: Dict, user_data: Dict, previous_report: Optional[Dict]) -> List[str]:
        """Generate advanced insights from risk data and history."""
        insights = []
        # TODO: Implement advanced insights logic
        return insights


class ReportService:
    """Unified report service - consolidates all report endpoints."""
    
    @staticmethod
    def save_report(user_id: str, user_data: Dict, risks: Dict, explanations: Dict, risk_score: Optional[float] = None) -> Tuple[bool, Any]:
        """
        Save health assessment report to database.
        
        Consolidates logic from:
        - /api/save-report
        - /api/reports (POST)
        """
        try:
            import uuid
            
            storage = get_report_storage()
            if risk_score is None:
                risk_score = PredictionService._compute_risk_score(risks)
            
            session_id = user_data.get('session_id', str(uuid.uuid4()))
            report_id = storage.save_report(
                session_id, user_data, risks, explanations,
                user_id=user_id, risk_score=risk_score
            )
            
            if report_id:
                return True, {
                    "report_id": report_id,
                    "session_id": session_id,
                    "created_at": datetime.now().isoformat(),
                    "user_id": user_id
                }
            else:
                return False, {"error": "Failed to save report"}
        except Exception as e:
            return False, {"error": str(e)}
    
    @staticmethod
    def get_reports(user_id: str, limit: int = None, offset: int = 0) -> Tuple[bool, Any]:
        """
        Retrieve user's health reports.
        
        Consolidates logic from:
        - /api/reports/<session_id>
        - /api/get-reports
        - /api/results
        """
        try:
            storage = get_report_storage()
            reports = storage.get_reports_by_user_id(user_id)
            
            # Apply pagination
            total = len(reports)
            if limit:
                reports = reports[offset:offset+limit]
            
            return True, {
                "user_id": user_id,
                "reports": reports,
                "count": len(reports),
                "total": total,
                "offset": offset,
                "limit": limit
            }
        except Exception as e:
            return False, {"error": str(e)}
    
    @staticmethod
    def get_report(report_id: int) -> Tuple[bool, Any]:
        """Retrieve specific report by ID."""
        try:
            storage = get_report_storage()
            report = storage.get_report(report_id)
            
            if not report:
                return False, {"error": "Report not found", "status": 404}
            
            return True, report
        except Exception as e:
            return False, {"error": str(e)}
    
    @staticmethod
    def get_latest_report(user_id: str) -> Tuple[bool, Any]:
        """
        Get latest report for user.
        
        Consolidates logic from:
        - /api/reports/latest
        - /api/health-plan/latest
        - /api/monitor/latest
        """
        try:
            storage = get_report_storage()
            report = storage.get_last_report(user_id)
            
            if not report:
                return False, {"error": "No reports found"}
            
            return True, report
        except Exception as e:
            return False, {"error": str(e)}
    
    @staticmethod
    def compare_reports(user_id: str, report_id1: int = None, report_id2: int = None) -> Tuple[bool, Any]:
        """
        Compare two reports to show progress.
        
        Consolidates logic from:
        - /api/compare-reports
        - /api/dashboard/compare
        """
        try:
            storage = get_report_storage()
            reports = storage.get_reports_by_user_id(user_id)
            
            if len(reports) < 2:
                return False, {"error": "Need at least 2 reports to compare"}
            
            # Get specific reports or use most recent and previous
            if report_id1 and report_id2:
                report1 = storage.get_report(report_id1)
                report2 = storage.get_report(report_id2)
            else:
                report1 = reports[-1]
                report2 = reports[-2]
            
            if not (report1 and report2):
                return False, {"error": "Could not find reports to compare"}
            
            comparison = {
                "report_1": report1,
                "report_2": report2,
                "metrics": {
                    "risk_change": f"{(report1['risk_score'] - report2['risk_score']) * 100:+.1f}%",
                    "heart_risk_change": f"{(report1['heart_risk'] - report2['heart_risk']) * 100:+.1f}%",
                    "diabetes_risk_change": f"{(report1['diabetes_risk'] - report2['diabetes_risk']) * 100:+.1f}%",
                }
            }
            
            return True, comparison
        except Exception as e:
            return False, {"error": str(e)}
    
    @staticmethod
    def delete_report(report_id: int) -> Tuple[bool, str]:
        """Delete a report."""
        try:
            storage = get_report_storage()
            success = storage.delete_report(report_id)
            
            if success:
                return True, "Report deleted successfully"
            else:
                return False, "Failed to delete report"
        except Exception as e:
            return False, str(e)


class DashboardService:
    """Dashboard data aggregation and trends."""

    @staticmethod
    def _parse_raw_number(value) -> Optional[float]:
        """Return a real numeric DB value, preserving missing/blank values as None."""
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

    @staticmethod
    def _parse_bp_systolic(value) -> Optional[float]:
        """Extract raw systolic BP from a stored DB value like 120 or '120/80'."""
        if value is None:
            return None
        if isinstance(value, str):
            value = value.strip()
            if not value:
                return None
            value = value.split('/', 1)[0].strip()
        return DashboardService._parse_raw_number(value)

    @staticmethod
    def _sort_reports_oldest_first(reports: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        def sort_key(report: Dict[str, Any]):
            created_at = report.get('created_at')
            if not created_at:
                return datetime.min
            try:
                return datetime.fromisoformat(str(created_at).replace('Z', '+00:00'))
            except ValueError:
                return datetime.min

        return sorted(reports, key=sort_key)

    @staticmethod
    def _build_chart_series(reports: List[Dict[str, Any]]) -> Dict[str, List[Any]]:
        """Format raw DB health values as aligned arrays for chart plotting."""
        chart_data = {
            "dates": [],
            "risk_scores": [],
            "glucose": [],
            "bp_systolic": [],
            "bmi": []
        }

        for report in DashboardService._sort_reports_oldest_first(reports):
            chart_data["dates"].append(report.get('created_at'))
            chart_data["risk_scores"].append(
                DashboardService._parse_raw_number(report.get('risk_score'))
            )
            chart_data["glucose"].append(
                DashboardService._parse_raw_number(report.get('user_glucose'))
            )
            chart_data["bp_systolic"].append(
                DashboardService._parse_bp_systolic(report.get('user_bp'))
            )
            chart_data["bmi"].append(
                DashboardService._parse_raw_number(report.get('user_bmi'))
            )

        return chart_data
    
    @staticmethod
    def get_dashboard_data(user_id: str) -> Tuple[bool, Any]:
        """
        Get all data for dashboard display.
        
        Consolidates:
        - /api/dashboard
        - /api/monitor/history
        - Report summaries
        """
        try:
            storage = get_report_storage()
            reports = storage.get_reports_by_user_id(user_id)
            
            if not reports:
                return False, {"error": "No data available"}
            
            latest = reports[-1] if reports else None
            
            return True, {
                "user_id": user_id,
                "latest_report": latest,
                "total_reports": len(reports),
                "reports": reports,
                "created_at": datetime.now().isoformat()
            }
        except Exception as e:
            return False, {"error": str(e)}
    
    @staticmethod
    def get_trends(user_id: str, days: int = 30) -> Tuple[bool, Any]:
        """
        Get health trends over time.
        
        Consolidates:
        - /api/dashboard/trends
        - Trend analysis logic
        """
        try:
            storage = get_report_storage()
            reports = storage.get_reports_by_user_id(user_id)
            
            if not reports:
                return False, {"error": "No data available"}
            
            # Filter reports within time range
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
            
            return True, DashboardService._build_chart_series(filtered_reports)
        except Exception as e:
            return False, {"error": str(e)}


class MedicationService:
    """Medication management - consolidates all medication endpoints."""
    
    @staticmethod
    def add_medication(user_id: str, medication_data: Dict) -> Tuple[bool, Any]:
        """
        Add medication to user's list.
        
        Consolidates:
        - /api/medications/add
        - /api/medications (POST)
        """
        try:
            # TODO: Implement medication database
            return True, {"medication_id": 1, "message": "Medication added"}
        except Exception as e:
            return False, {"error": str(e)}
    
    @staticmethod
    def get_medications(user_id: str) -> Tuple[bool, Any]:
        """
        Get user's medications.
        
        Consolidates:
        - /api/medications/list
        - /api/medications (GET)
        """
        try:
            # TODO: Implement medication database
            return True, {"medications": []}
        except Exception as e:
            return False, {"error": str(e)}
    
    @staticmethod
    def mark_medication_taken(user_id: str, medication_id: int) -> Tuple[bool, Any]:
        """Mark medication as taken."""
        try:
            # TODO: Implement medication tracking
            return True, {"message": "Medication marked as taken"}
        except Exception as e:
            return False, {"error": str(e)}


class ReminderService:
    """Reminder and notification management."""
    
    @staticmethod
    def get_reminders(user_id: str) -> Tuple[bool, Any]:
        """Get user's reminders."""
        try:
            # TODO: Implement reminder database
            return True, {"reminders": []}
        except Exception as e:
            return False, {"error": str(e)}
    
    @staticmethod
    def create_reminder(user_id: str, reminder_data: Dict) -> Tuple[bool, Any]:
        """Create new reminder."""
        try:
            # TODO: Implement reminder database
            return True, {"reminder_id": 1, "message": "Reminder created"}
        except Exception as e:
            return False, {"error": str(e)}


class ActivityService:
    """Activity tracking - consolidates /api/daily-activity and /api/activity-tracking endpoints."""
    
    @staticmethod
    def log_activity(user_id: str, activity_data: Dict) -> Tuple[bool, Any]:
        """
        Log daily activity.
        
        Consolidates:
        - /api/daily-activity/log
        - /api/activity-tracking/update
        """
        try:
            # TODO: Implement activity database
            return True, {"activity_id": 1, "message": "Activity logged"}
        except Exception as e:
            return False, {"error": str(e)}
    
    @staticmethod
    def get_daily_activity(user_id: str, date: str = None) -> Tuple[bool, Any]:
        """
        Get activity for specific day.
        
        Consolidates:
        - /api/daily-activity/today
        """
        try:
            # TODO: Implement activity database
            return True, {"activities": []}
        except Exception as e:
            return False, {"error": str(e)}
    
    @staticmethod
    def get_weekly_activity(user_id: str) -> Tuple[bool, Any]:
        """
        Get activity for past week.
        
        Consolidates:
        - /api/daily-activity/week
        """
        try:
            # TODO: Implement activity database
            return True, {"activities": []}
        except Exception as e:
            return False, {"error": str(e)}


class HealthPlanService:
    """Health plan generation and management."""
    
    @staticmethod
    def get_health_plan(user_id: str) -> Tuple[bool, Any]:
        """
        Get personalized health plan.
        
        Consolidates:
        - /api/health-plan/latest
        - /api/health-plan/daily
        - /api/health-plan/diet
        - /api/health-plan/reminders
        """
        try:
            storage = get_report_storage()
            latest_report = storage.get_last_report(user_id)
            
            if not latest_report:
                return False, {"error": "No health data available"}
            
            # Generate health plan from latest report
            health_plan = {
                "user_id": user_id,
                "latest_report": latest_report,
                "daily_recommendations": [],  # TODO: Generate from risk assessment
                "diet_plan": [],  # TODO: Generate from risk assessment
                "reminders": [],  # TODO: Generate from risk assessment
                "created_at": datetime.now().isoformat()
            }
            
            return True, health_plan
        except Exception as e:
            return False, {"error": str(e)}
