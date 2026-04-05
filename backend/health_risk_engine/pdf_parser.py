"""
health_risk_engine/pdf_parser.py

Extracts medical metrics from PDF reports using regex patterns.
Handles various PDF formats and medical report layouts.
"""

import re
from typing import Dict, Optional, Any


def _safe_extract_number(value: str, decimal_places: int = 2) -> Optional[float]:
    """Safely extract and convert numeric value."""
    if not value:
        return None
    try:
        # Remove units and clean up
        cleaned = re.sub(r'[^\d.,]', '', str(value).strip())
        if not cleaned:
            return None
        # Handle comma as decimal separator
        cleaned = cleaned.replace(',', '.')
        return float(cleaned) if cleaned else None
    except (ValueError, TypeError):
        return None


class MedicalReportParser:
    """Parse medical metrics from PDF report text."""
    
    def __init__(self):
        """Initialize with regex patterns for common medical markers."""
        self.patterns = {
            'name': [
                r'(?:patient\s+)?name[:\s]+([A-Za-z\s]+?)(?:\n|$|,)',
                r'(?:name|pt\s+name)[:\s]+([A-Za-z\s]+?)(?:\n|,)',
                r'^([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)(?:\n|$)',
            ],
            'age': [
                r'(?:age|yrs?|years\s+old)[:\s]*(\d{1,3})\s*(?:yrs?|years?|y\.o\.)?',
                r'(?:age|yrs?)[:\s]*(\d{1,3})',
                r'age\s*\(.*?\)[:\s]*(\d{1,3})',  # Matches "Age (yrs): 45"
                r'age\s+in\s+years[:\s]*(\d{1,3})',  # Matches "Age in years: 45"
                r'(\d{1,3})\s+(?:years old|year old|yrs old|y\.o\.)',
                r'(?:DOB|date\s+of\s+birth)[:\s]*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
            ],
            'gender': [
                r'(?:gender|sex)[:\s]*(male|female|m|f|other|Male|Female|M|F|Other)',
                r'(?:gender|sex)[=\s:]+([MF])',
                r'([Mm]ale|[Ff]emale)',
            ],
            'glucose': [
                r'(?:fasting\s+)?glucose[:\s]+(\d+(?:\.\d+)?)\s*(?:mg/dL|mg/dl)',
                r'blood\s+glucose[:\s]+(\d+(?:\.\d+)?)',
                r'glucose[:\s]+(\d+(?:\.\d+)?)',
                r'(?:FBS|fasting.*glucose)[:\s]+(\d+(?:\.\d+)?)',
            ],
            'hba1c': [
                r'(?:HbA1c|A1C|A1c|Hb1Ac)[:\s]+(\d+(?:\.\d+)?)\s*%?',
                r'glycated\s+hemoglobin[:\s]+(\d+(?:\.\d+)?)',
            ],
            'systolic_bp': [
                r'(?:systolic|sys)[\s:]+(\d{2,3})\s*(?:mmHg)?',
                r'blood\s+pressure[\s:]+(\d{2,3})\s*[/\\]\s*\d{2,3}',
                r'BP[\s:]+(\d{2,3})\s*[/\\]\s*\d{2,3}',
            ],
            'diastolic_bp': [
                r'(?:diastolic|dia)[\s:]+(\d{2,3})\s*(?:mmHg)?',
                r'blood\s+pressure[\s:]+\d{2,3}\s*[/\\]\s*(\d{2,3})',
                r'BP[\s:]+\d{2,3}\s*[/\\]\s*(\d{2,3})',
            ],
            'total_cholesterol': [
                r'(?:total\s+)?cholesterol[:\s]+(\d+(?:\.\d+)?)\s*(?:mg/dL|mg/dl)',
                r'(?:total\s+)?cholesterol[:\s]+(\d+(?:\.\d+)?)',
            ],
            'ldl': [
                r'(?:LDL|LDL-C|ldl|bad\s+cholesterol)[:\s]+(\d+(?:\.\d+)?)',
                r'(?:LDL|ldl)[\s:]+(\d+)',
            ],
            'hdl': [
                r'(?:HDL|HDL-C|hdl|good\s+cholesterol)[:\s]+(\d+(?:\.\d+)?)',
                r'(?:HDL|hdl)[\s:]+(\d+)',
            ],
            'triglycerides': [
                r'triglycerides[:\s]+(\d+(?:\.\d+)?)\s*(?:mg/dL|mg/dl)?',
                r'(?:TRIG|TG)[:\s]+(\d+(?:\.\d+)?)',
            ],
            'bmi': [
                r'BMI[:\s]+(\d+(?:\.\d+)?)',
                r'body\s+mass\s+index[:\s]+(\d+(?:\.\d+)?)',
            ],
            'weight': [
                r'weight[:\s]+(\d+(?:\.\d+)?)\s*(?:kg|lbs?|pounds?)',
            ],
            'height': [
                r'height[:\s]+(\d+(?:\.\d+)?)\s*(?:cm|m|ft|inches?)',
            ],
        }
    
    def extract_metrics(self, text: str) -> Dict[str, Any]:
        """
        Extract medical metrics from report text.
        
        Args:
            text: Cleaned text from PDF
        
        Returns:
            Dict with extracted metrics
        """
        # Normalize text
        text_lower = text.lower()
        text_clean = text.replace('\n', ' ').replace('\t', ' ')
        
        results = {}
        
        # Extract demographic information
        name = self._extract_name(text)
        if name:
            results['name'] = name
        
        age = self._extract_age(text)
        if age:
            results['age'] = age
        
        gender = self._extract_gender(text)
        if gender:
            results['gender'] = gender
        
        # Extract glucose
        glucose = self._extract_metric(text_clean, 'glucose', text_lower)
        if glucose:
            results['glucose'] = glucose
        
        # Extract HbA1c
        hba1c = self._extract_metric(text_clean, 'hba1c', text_lower)
        if hba1c:
            results['hba1c'] = hba1c
        
        # Extract blood pressure (both systolic and diastolic)
        systolic = self._extract_metric(text_clean, 'systolic_bp', text_lower)
        diastolic = self._extract_metric(text_clean, 'diastolic_bp', text_lower)
        if systolic and diastolic:
            results['blood_pressure'] = f"{int(systolic)}/{int(diastolic)}"
        elif systolic:
            results['blood_pressure_systolic'] = systolic
        
        # Extract cholesterol markers
        total_chol = self._extract_metric(text_clean, 'total_cholesterol', text_lower)
        if total_chol:
            results['total_cholesterol'] = total_chol
        
        ldl = self._extract_metric(text_clean, 'ldl', text_lower)
        if ldl:
            results['ldl'] = ldl
        
        hdl = self._extract_metric(text_clean, 'hdl', text_lower)
        if hdl:
            results['hdl'] = hdl
        
        triglycerides = self._extract_metric(text_clean, 'triglycerides', text_lower)
        if triglycerides:
            results['triglycerides'] = triglycerides
        
        # Extract BMI
        bmi = self._extract_metric(text_clean, 'bmi', text_lower)
        if bmi:
            results['bmi'] = bmi
        
        # Extract weight and height
        weight = self._extract_metric(text_clean, 'weight', text_lower)
        if weight:
            results['weight'] = weight
        
        height = self._extract_metric(text_clean, 'height', text_lower)
        if height:
            results['height'] = height
        
        return results
    
    def _extract_metric(self, text: str, metric: str, text_lower: str) -> Optional[float]:
        """Extract single metric using regex patterns."""
        if metric not in self.patterns:
            return None
        
        for pattern in self.patterns[metric]:
            match = re.search(pattern, text_lower, re.IGNORECASE)
            if match:
                value = match.group(1)
                return _safe_extract_number(value)
        
        return None
    
    def _extract_name(self, text: str) -> Optional[str]:
        """Extract patient name from report text."""
        if 'name' not in self.patterns:
            return None
        
        for pattern in self.patterns['name']:
            match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
            if match:
                name = match.group(1).strip()
                # Filter out short matches or numbers
                if len(name) >= 3 and not name.isdigit():
                    return name
        
        return None
    
    def _extract_age(self, text: str) -> Optional[int]:
        """Extract patient age from report text."""
        if 'age' not in self.patterns:
            return None
        
        text_lower = text.lower()
        
        # Try age patterns first
        for pattern in self.patterns['age']:
            match = re.search(pattern, text_lower, re.IGNORECASE)
            if match:
                value = match.group(1)
                # If it looks like a date (contains /)
                if '/' in value or '-' in value:
                    # Calculate age from DOB (approximate)
                    try:
                        import datetime
                        parts = re.split(r'[/-]', value)
                        if len(parts) == 3:
                            month, day, year = int(parts[0]), int(parts[1]), int(parts[2])
                            # Handle 2-digit years
                            if year < 100:
                                year = 1900 + year if year > 50 else 2000 + year
                            dob = datetime.date(year, month, day)
                            today = datetime.date.today()
                            age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
                            if 1 <= age <= 150:  # Sanity check
                                return age
                    except:
                        pass
                else:
                    # Direct age number
                    try:
                        age = int(value)
                        if 1 <= age <= 150:  # Sanity check
                            return age
                    except:
                        pass
        
        return None
    
    def _extract_gender(self, text: str) -> Optional[str]:
        """Extract patient gender from report text."""
        if 'gender' not in self.patterns:
            return None
        
        text_lower = text.lower()
        
        for pattern in self.patterns['gender']:
            match = re.search(pattern, text_lower, re.IGNORECASE)
            if match:
                value = match.group(1).lower().strip()
                # Normalize
                if value.startswith('m'):
                    return 'male'
                elif value.startswith('f'):
                    return 'female'
                else:
                    return value
        
        return None
    
    def extract_from_pdf(self, file_path: str) -> Dict[str, Any]:
        """
        Extract metrics from PDF file.
        
        Args:
            file_path: Path to PDF file
        
        Returns:
            Dict with extracted metrics
        """
        try:
            # Try pdfplumber first
            try:
                import pdfplumber
                text = ""
                with pdfplumber.open(file_path) as pdf:
                    for page in pdf.pages:
                        extracted_text = page.extract_text()
                        if extracted_text:
                            text += extracted_text + "\n"
            except ImportError:
                # Fallback to PyMuPDF
                try:
                    import fitz
                    text = ""
                    doc = fitz.open(file_path)
                    for page in doc:
                        text += page.get_text() + "\n"
                    doc.close()
                except ImportError:
                    return {
                        "error": "PDF extraction requires pdfplumber or PyMuPDF. Install with: pip install pdfplumber"
                    }
            
            if not text:
                return {"error": "No text could be extracted from PDF"}
            
            # Extract metrics from text
            metrics = self.extract_metrics(text)
            metrics['extracted_text_preview'] = text[:500]  # First 500 chars for reference
            
            return metrics
        
        except Exception as e:
            return {"error": f"Failed to parse PDF: {str(e)}"}


def get_pdf_parser():
    """Get a PDF parser instance."""
    return MedicalReportParser()
