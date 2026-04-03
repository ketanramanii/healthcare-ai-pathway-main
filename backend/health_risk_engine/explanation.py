"""
health_risk_engine/explanation.py

Explanation engine for AI-Powered Preventive Health Risk Assessment System.
Generates human-readable explanations for risk predictions.
"""

def explain_risk(risk_results, user_data):
    """
    Generate explanations for each risk and overall result.
    Args:
        risk_results: dict from calculate_health_risk
        user_data: dict of user input values
    Returns:
        dict with explanations for each risk and overall
    """
    explanations = {}
    
    # Heart Risk Explanation
    heart_risk = risk_results.get('heart_risk')
    if heart_risk is not None and heart_risk > 0:
        heart_pct = f"{heart_risk:.0%}"
        explanations['heart_risk'] = (
            f"Heart disease risk is {heart_pct}. "
            "This is based on your provided health metrics. "
            "Regular exercise, manage blood pressure, and maintain healthy cholesterol levels."
        )
    else:
        explanations['heart_risk'] = "Insufficient data to assess heart disease risk. Please provide more health information."
    
    # Diabetes Risk Explanation
    diabetes_risk = risk_results.get('diabetes_risk')
    if diabetes_risk is not None and diabetes_risk > 0:
        diabetes_pct = f"{diabetes_risk:.0%}"
        explanations['diabetes_risk'] = (
            f"Diabetes risk is {diabetes_pct}. "
            "This is based on your provided health metrics. "
            "Regular exercise and a balanced diet can help lower your risk."
        )
    else:
        explanations['diabetes_risk'] = "Insufficient data to assess diabetes risk. Please provide glucose levels and other health information."
    
    # Overall Risk Explanation
    overall = risk_results.get('overall_risk', 'Unknown')
    if overall == 'Low':
        explanations['overall_risk'] = "Your overall health risk is low. Keep up the good habits!"
    elif overall == 'Moderate':
        explanations['overall_risk'] = "Your overall health risk is moderate. Consider lifestyle improvements and regular checkups."
    elif overall == 'High':
        explanations['overall_risk'] = "Your overall health risk is high. Please consult a healthcare professional soon."
    else:
        explanations['overall_risk'] = "Unable to determine overall health risk. Please provide more health information."
    
    # Risk Factors Explanation
    risk_factors = risk_results.get('risk_factors', [])
    if risk_factors:
        explanations['risk_factors'] = f"Top risk factors: {', '.join(risk_factors)}"
    else:
        explanations['risk_factors'] = "No significant risk factors identified in your current data."
    
    return explanations
