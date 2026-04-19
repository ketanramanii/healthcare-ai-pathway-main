"""
health_risk_engine/explanation.py

Explanation engine for AI-Powered Preventive Health Risk Assessment System.
Generates human-readable explanations for risk predictions.
"""

def _parse_numeric(value):
    """Parse numeric value safely."""
    try:
        if value is None:
            return None
        if isinstance(value, (int, float)):
            return float(value)
        if isinstance(value, str):
            if '/' in value:
                return float(value.split('/')[0].strip())
            return float(value)
        return None
    except (ValueError, TypeError):
        return None


def generate_advanced_insights(current_risks, current_user_data, previous_report=None):
    """
    Generate intelligent insights by comparing current data with previous report.
    
    Args:
        current_risks: dict of current risk calculations
        current_user_data: dict of current user data
        previous_report: dict of previous report data (optional)
    
    Returns:
        list of insight strings
    """
    insights = []
    
    # If no previous report, provide onboarding insights
    if not previous_report:
        curr_bmi = _parse_numeric(current_user_data.get('bmi'))
        curr_glucose = _parse_numeric(current_user_data.get('glucose'))
        curr_bp = _parse_numeric(current_user_data.get('bp') or current_user_data.get('blood_pressure'))
        
        # BMI insights
        if curr_bmi:
            if curr_bmi < 18.5:
                insights.append("📊 Your BMI is in the underweight range. Ensure adequate nutrition and strength training.")
            elif curr_bmi < 25:
                insights.append("✅ Your BMI is healthy. Maintain current lifestyle habits.")
            elif curr_bmi < 30:
                insights.append("⚠️ Your BMI is overweight. Consider increased exercise and dietary adjustments.")
            else:
                insights.append("🚨 Your BMI indicates obesity. Consult a healthcare provider for personalized guidance.")
        
        # Glucose insights
        if curr_glucose:
            if curr_glucose < 100:
                insights.append("✅ Your glucose level is in the healthy fasting range.")
            elif curr_glucose < 126:
                insights.append("⚠️ Your glucose is elevated. Reduce sugary foods and increase physical activity.")
            else:
                insights.append("🚨 Your glucose is high. Consult your doctor for diabetes screening.")
        
        # Blood pressure insights
        if curr_bp:
            if curr_bp < 120:
                insights.append("✅ Your blood pressure is normal. Keep up healthy habits.")
            elif curr_bp < 140:
                insights.append("⚠️ Your blood pressure is elevated. Reduce salt intake and manage stress.")
            else:
                insights.append("🚨 Your blood pressure is high. Seek medical advice promptly.")
        
        return insights
    
    # Compare with previous report
    prev_bmi = _parse_numeric(previous_report.get('user_bmi'))
    prev_glucose = _parse_numeric(previous_report.get('user_glucose'))
    prev_bp = _parse_numeric(previous_report.get('user_bp'))
    prev_risk_score = _parse_numeric(previous_report.get('risk_score'))
    
    curr_bmi = _parse_numeric(current_user_data.get('bmi'))
    curr_glucose = _parse_numeric(current_user_data.get('glucose'))
    curr_bp = _parse_numeric(current_user_data.get('bp') or current_user_data.get('blood_pressure'))
    curr_risk_score = _parse_numeric(current_risks.get('overall_risk'))
    
    # BMI Trend
    if prev_bmi is not None and curr_bmi is not None:
        bmi_change = curr_bmi - prev_bmi
        if bmi_change > 0.5:
            insights.append(f"📈 Your BMI increased by {abs(bmi_change):.1f}. Increase physical activity to reverse this trend.")
        elif bmi_change < -0.5:
            insights.append(f"📉 Great job! Your BMI decreased by {abs(bmi_change):.1f}. Keep up the exercise and healthy eating!")
        else:
            # Even if stable, mention if it's in high-risk range
            if curr_bmi >= 30:
                insights.append(f"⚠️ Your BMI is stable at {curr_bmi:.1f}, but remains in the obese range. Focus on exercise and nutrition to lower it.")
            elif curr_bmi >= 25:
                insights.append(f"➡️ Your BMI is stable at {curr_bmi:.1f} (overweight). Consider increasing physical activity.")
            else:
                insights.append(f"✅ Your BMI is stable at {curr_bmi:.1f}. Maintain current health practices.")
    
    # Glucose Trend
    if prev_glucose is not None and curr_glucose is not None:
        glucose_change = curr_glucose - prev_glucose
        if glucose_change > 10:
            insights.append(f"⚠️ Your glucose increased by {abs(glucose_change):.0f} mg/dL. Review your diet and monitor closely.")
        elif glucose_change < -10:
            insights.append(f"✅ Excellent! Your glucose improved by {abs(glucose_change):.0f} mg/dL. Your dietary changes are working!")
        else:
            # Even if stable, mention if it's in high-risk range
            if curr_glucose >= 126:
                insights.append(f"🚨 Your glucose is stable at {curr_glucose:.0f} mg/dL, but remains elevated (pre-diabetic/diabetic range). Consult your doctor for diabetes screening.")
            elif curr_glucose >= 100:
                insights.append(f"⚠️ Your glucose is stable at {curr_glucose:.0f} mg/dL (elevated fasting). Reduce sugary foods and increase physical activity.")
            else:
                insights.append(f"✅ Your glucose remains stable in the healthy range.")
    
    # Blood Pressure Trend
    if prev_bp is not None and curr_bp is not None:
        bp_change = curr_bp - prev_bp
        if bp_change > 5:
            insights.append(f"⚠️ Your systolic blood pressure increased by {abs(bp_change):.0f} mmHg. Reduce sodium and manage stress.")
        elif bp_change < -5:
            insights.append(f"🎉 Your blood pressure improved by {abs(bp_change):.0f} mmHg! Your lifestyle changes are paying off.")
        else:
            # Even if stable, mention if it's in high-risk range
            if curr_bp >= 140:
                insights.append(f"🚨 Your blood pressure is stable at {curr_bp:.0f} mmHg, but remains in the high range. Seek medical advice and reduce sodium intake.")
            elif curr_bp >= 130:
                insights.append(f"⚠️ Your blood pressure is stable at {curr_bp:.0f} mmHg (elevated). Manage stress and reduce salt consumption.")
            else:
                insights.append(f"✅ Your blood pressure is stable. Keep up your current routine.")
    
    # Overall Health Trend (only if sufficient data)
    # Only generate trend insights if we have complete data from both periods
    has_complete_prev = (prev_bmi is not None and prev_glucose is not None and prev_bp is not None)
    has_complete_curr = (curr_bmi is not None and curr_glucose is not None and curr_bp is not None)
    
    if prev_risk_score is not None and curr_risk_score is not None and has_complete_prev and has_complete_curr:
        risk_pct = (curr_risk_score - prev_risk_score) * 100
        if risk_pct > 5:
            insights.append("🚨 Your overall health risk is increasing. Consider consulting a healthcare provider.")
        elif risk_pct < -5:
            insights.append("🏆 Your overall health risk is decreasing! Your efforts are making a real difference.")
        else:
            insights.append("👍 Your overall health risk remains consistent. Stay vigilant with preventive care.")
    else:
        # If data is incomplete, don't make trend claims
        if curr_risk_score is not None:
            insights.append("💡 Based on current inputs, maintain regular checkups to track your health trajectory over time.")
    
    # Smoking Status Insight
    curr_smoking = current_user_data.get('smoking', '').lower()
    if curr_smoking in ['yes', 'true', '1']:
        prev_smoking = previous_report.get('user_smoking', '').lower()
        if prev_smoking not in ['yes', 'true', '1']:
            insights.append("⚠️ Smoking status changed to active. This significantly increases your health risks.")
        else:
            insights.append("💡 Quitting smoking would have the biggest impact on your health. We recommend consulting a cessation specialist.")
    else:
        prev_smoking = previous_report.get('user_smoking', '').lower()
        if prev_smoking in ['yes', 'true', '1']:
            insights.append("🎉 Congratulations on quitting smoking! This is the single best step for your health.")
    
    return insights if insights else ["📊 Keep tracking your health metrics to see personalized insights over time."]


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
