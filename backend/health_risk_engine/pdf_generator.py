"""
health_risk_engine/pdf_generator.py

PDF report generation for health risk assessments.
Uses reportlab library for PDF creation.
"""

try:
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
    HAS_REPORTLAB = True
except ImportError:
    HAS_REPORTLAB = False
    print("[WARN] reportlab not installed. PDF generation will be disabled.")

from datetime import datetime
import io


class PDFReportGenerator:
    """Generate PDF reports for health risk assessments."""
    
    def __init__(self):
        if not HAS_REPORTLAB:
            raise ImportError("reportlab is required for PDF generation. Install with: pip install reportlab")
    
    def generate_report(self, user_data, risk_results, explanations):
        """
        Generate a PDF report of health risk assessment.
        
        Args:
            user_data: Dict of user input data
            risk_results: Dict of calculated risks
            explanations: Dict of risk explanations
        
        Returns:
            BytesIO object containing PDF data
        """
        # Create PDF in memory
        pdf_buffer = io.BytesIO()
        
        doc = SimpleDocTemplate(
            pdf_buffer,
            pagesize=letter,
            rightMargin=0.75*inch,
            leftMargin=0.75*inch,
            topMargin=0.75*inch,
            bottomMargin=0.75*inch
        )
        
        # Container for PDF elements
        elements = []
        styles = getSampleStyleSheet()
        
        # Custom styles
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#667eea'),
            spaceAfter=6,
            alignment=TA_CENTER,
            fontName='Helvetica-Bold'
        )
        
        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontSize=14,
            textColor=colors.HexColor('#667eea'),
            spaceAfter=10,
            spaceBefore=10,
            fontName='Helvetica-Bold'
        )
        
        # Title
        elements.append(Paragraph("Health Risk Assessment Report", title_style))
        elements.append(Paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}", styles['Normal']))
        elements.append(Spacer(1, 0.3*inch))
        
        # User Information Section
        elements.append(Paragraph("1. User Information", heading_style))
        user_info_data = [
            ['Field', 'Value'],
            ['Age', str(user_data.get('age', 'N/A'))],
            ['Gender', str(user_data.get('gender', 'N/A')).title()],
            ['BMI', f"{user_data.get('bmi', 'N/A')}"],
            ['Glucose Level', f"{user_data.get('glucose', 'N/A')} mg/dL"],
            ['Smoking Status', str(user_data.get('smoking', 'N/A')).title()],
            ['Exercise Level', str(user_data.get('exercise', 'N/A')).title()],
        ]
        
        user_table = Table(user_info_data, colWidths=[2.5*inch, 3.5*inch])
        user_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#667eea')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f5f5f5')])
        ]))
        elements.append(user_table)
        elements.append(Spacer(1, 0.2*inch))
        
        # Risk Assessment Section
        elements.append(Paragraph("2. Risk Assessment Results", heading_style))
        
        # Convert numeric overall_risk to category for display
        overall_risk_value = risk_results.get('overall_risk', 'Unknown')
        if isinstance(overall_risk_value, (int, float)):
            numeric_val = float(overall_risk_value)
            if numeric_val >= 0.6:
                overall_risk_category = 'High'
            elif numeric_val >= 0.3:
                overall_risk_category = 'Moderate'
            else:
                overall_risk_category = 'Low'
        else:
            overall_risk_category = str(overall_risk_value)
        
        risk_data = [
            ['Condition', 'Risk Level', 'Category'],
            [
                'Heart Disease',
                f"{risk_results.get('heart_risk', 0)*100:.1f}%",
                overall_risk_category
            ],
            [
                'Diabetes',
                f"{risk_results.get('diabetes_risk', 0)*100:.1f}%",
                overall_risk_category
            ],
        ]
        
        risk_table = Table(risk_data, colWidths=[2.5*inch, 1.5*inch, 2*inch])
        risk_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#667eea')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ]))
        elements.append(risk_table)
        elements.append(Spacer(1, 0.2*inch))
        
        # Confidence Level
        elements.append(Paragraph(f"Assessment Confidence: {risk_results.get('confidence', 'Unknown')}", styles['Normal']))
        elements.append(Spacer(1, 0.2*inch))
        
        # Risk Factors Section
        if risk_results.get('risk_factors'):
            elements.append(Paragraph("3. Identified Risk Factors", heading_style))
            for factor in risk_results.get('risk_factors', []):
                elements.append(Paragraph(f"• {factor}", styles['Normal']))
            elements.append(Spacer(1, 0.2*inch))
        
        # Explanations Section
        elements.append(Paragraph("4. Detailed Explanations", heading_style))
        
        for key, explanation in explanations.items():
            if key != 'risk_factors':
                label = key.replace('_', ' ').title()
                elements.append(Paragraph(f"<b>{label}:</b> {explanation}", styles['Normal']))
                elements.append(Spacer(1, 0.1*inch))
        
        elements.append(Spacer(1, 0.2*inch))
        
        # Specialists Section
        if risk_results.get('specialists'):
            elements.append(Paragraph("5. Recommended Healthcare Specialists", heading_style))
            for specialist in risk_results.get('specialists', []):
                elements.append(Paragraph(f"• {specialist}", styles['Normal']))
            elements.append(Spacer(1, 0.2*inch))
        
        # Recommendations Section
        elements.append(Paragraph("6. Recommendations", heading_style))
        recommendations = [
            "• Maintain a balanced diet rich in fruits, vegetables, and whole grains",
            "• Engage in regular physical activity (at least 150 minutes per week)",
            "• Maintain a healthy weight (BMI 18.5-24.9)",
            "• Avoid smoking and limit alcohol consumption",
            "• Manage stress through meditation or exercise",
            "• Have regular health checkups with your healthcare provider",
            "• Monitor your vital signs regularly",
        ]
        for rec in recommendations:
            elements.append(Paragraph(rec, styles['Normal']))
        
        elements.append(Spacer(1, 0.3*inch))
        
        # Footer
        footer_style = ParagraphStyle(
            'Footer',
            parent=styles['Normal'],
            fontSize=9,
            textColor=colors.grey,
            alignment=TA_CENTER
        )
        elements.append(Paragraph(
            "This report is for informational purposes only and should not be considered medical advice. "
            "Please consult with a healthcare professional for accurate diagnosis and treatment.",
            footer_style
        ))
        
        # Build PDF
        doc.build(elements)
        
        # Get PDF data
        pdf_buffer.seek(0)
        return pdf_buffer
    
    def save_to_file(self, user_data, risk_results, explanations, filepath):
        """
        Generate and save PDF report to file.
        
        Args:
            user_data: Dict of user input data
            risk_results: Dict of calculated risks
            explanations: Dict of risk explanations
            filepath: Path to save PDF file
        
        Returns:
            True if successful, False otherwise
        """
        try:
            pdf_buffer = self.generate_report(user_data, risk_results, explanations)
            
            with open(filepath, 'wb') as f:
                f.write(pdf_buffer.getvalue())
            
            print(f"[OK] PDF report saved to {filepath}")
            return True
        
        except Exception as e:
            print(f"[ERROR] Failed to save PDF report: {e}")
            return False


def get_pdf_generator():
    """Get a PDF generator instance."""
    if not HAS_REPORTLAB:
        return None
    return PDFReportGenerator()
