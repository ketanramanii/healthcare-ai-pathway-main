"""
Diagnostic tool to debug age and gender extraction issues
"""
import sys
sys.path.insert(0, 'backend')

from backend.health_risk_engine.pdf_parser import get_pdf_parser

# Test various report formats to see which ones extract age/gender
test_cases = [
    ("Format 1: Standard", """
PATIENT DEMOGRAPHICS:
Name: John Smith
Age: 45
Gender: Male
DOB: 01/15/1980

VITAL SIGNS:
Blood Pressure: 140/90
Glucose: 120
    """),
    
    ("Format 2: Condensed", """
Age: 45
Sex: M
BP: 140/90
Glucose: 120
    """),
    
    ("Format 3: With spaces", """
Age : 45
Gender : Female
Blood Pressure : 140/90
    """),
    
    ("Format 4: Abbreviations", """
Pt Name: Jennifer Davis
Age (yrs): 38
Sex: F
BP: 135/82
    """),
    
    ("Format 5: Full spellings", """
Patient name: Robert Johnson
Age in years: 52
Gender: male
SBP/DBP: 145/93
    """),
    
    ("Format 6: Medical shorthand", """
Pt: Sarah Wilson
DOB: 06/20/1975  
Gender: Female
BP: 130/85
    """),
]

parser = get_pdf_parser()

print("\n" + "="*90)
print("DIAGNOSTIC: Testing Age & Gender Extraction on Multiple Report Formats")
print("="*90)

for title, report in test_cases:
    print(f"\n{title}")
    print("-" * 90)
    print("Report content:")
    print(report[:100] + "..." if len(report) > 100 else report)
    
    metrics = parser.extract_metrics(report)
    
    age = metrics.get('age')
    gender = metrics.get('gender')
    name = metrics.get('name')
    bp = metrics.get('blood_pressure')
    glucose = metrics.get('glucose')
    
    print(f"\nExtracted:")
    print(f"  Name:   {name if name else '❌ NOT FOUND'}")
    print(f"  Age:    {age if age else '❌ NOT FOUND'}")
    print(f"  Gender: {gender if gender else '❌ NOT FOUND'}")
    print(f"  BP:     {bp if bp else '❌ NOT FOUND'}")
    print(f"  Glucose:{glucose if glucose else '❌ NOT FOUND'}")

print("\n" + "="*90)
print("RECOMMENDATION:")
print("="*90)
print("""
If your report is NOT showing age/gender extraction:

1. Open your uploaded PDF in a text editor or PDF viewer
2. Look for patterns like:
   - "Age: XX" or "Age (years): XX"
   - "Gender: Male/Female" or "Sex: M/F"
   - "DOB: MM/DD/YYYY"

3. If your format is different, contact support with a sample

For now, you can MANUALLY enter Age and Gender in the form, and they 
will be preserved in the report for future uploads.
""")
