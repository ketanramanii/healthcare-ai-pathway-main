"""
Test the actual PDF file that the user is uploading
"""
import sys
sys.path.insert(0, 'backend')

from backend.health_risk_engine.pdf_parser import get_pdf_parser

pdf_path = r"C:\Users\Anas Inamdar\Downloads\sample_medical_report.pdf"

print("\n" + "="*90)
print("ANALYZING USER'S ACTUAL PDF FILE")
print("="*90)
print(f"File: {pdf_path}\n")

parser = get_pdf_parser()

print("Step 1: Extracting text from PDF...")
try:
    metrics = parser.extract_from_pdf(pdf_path)
except Exception as e:
    print(f"Error with extract_from_pdf: {e}")
    print("\nTrying text extraction directly...")
    try:
        import pdfplumber
        with pdfplumber.open(pdf_path) as pdf:
            text = ""
            for page in pdf.pages:
                text += page.extract_text() or ""
        print(f"\nRaw text from PDF:")
        print("-" * 90)
        print(text[:500] if len(text) > 500 else text)
        print("-" * 90)
        
        print("\nNow parsing with extract_metrics()...")
        metrics = parser.extract_metrics(text)
    except Exception as e2:
        print(f"Error: {e2}")
        sys.exit(1)

print("\nStep 2: Extracted Metrics:")
print("-" * 90)

if metrics:
    for key, value in metrics.items():
        print(f"  {key:25} = {value}")
    
    print("\n" + "-" * 90)
    print("Form Auto-Fill Mapping:")
    print("-" * 90)
    
    mapping = {
        'name': 'text input',
        'age': 'number input',
        'gender': 'select dropdown',
        'glucose': 'number input',
        'bmi': 'number input',
        'blood_pressure': 'text input (BP)',
        'hba1c': 'number input',
        'total_cholesterol': 'number input',
        'triglycerides': 'number input',
        'weight': 'number input',
        'height': 'number input',
    }
    
    for field, field_type in mapping.items():
        value = metrics.get(field)
        status = f"✓ {value}" if value else "❌ MISSING"
        print(f"  {field:20} ({field_type:25}) → {status}")
    
    print("\n" + "="*90)
    print("DIAGNOSIS:")
    print("="*90)
    
    missing = [k for k in mapping if not metrics.get(k)]
    if missing:
        print(f"\n🔴 These fields are NOT being extracted:")
        for field in missing:
            print(f"   ❌ {field}")
    
    if metrics.get('blood_pressure'):
        print(f"\n✅ Blood Pressure IS extracted: {metrics.get('blood_pressure')}")
    
    if not metrics.get('age'):
        print(f"\n⚠️  AGE not found - Check if PDF contains age/DOB information")
    if not metrics.get('gender'):
        print(f"\n⚠️  GENDER not found - Check if PDF contains gender/sex information")
    if not metrics.get('name'):
        print(f"\n⚠️  NAME not found - Check if PDF contains patient name")
else:
    print("No metrics extracted!")

print("\n" + "="*90)
