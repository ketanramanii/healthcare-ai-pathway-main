"""
File upload routes - using Blueprint to ensure proper registration.
This bypasses Werkzeug routing issues with certain endpoint definitions.
"""

from flask import Blueprint, request, jsonify
import os
import time
from werkzeug.utils import secure_filename

upload_bp = Blueprint('upload', __name__)

def get_config_values():
    """Get config from parent app."""
    from app import app
    return {
        'UPLOAD_FOLDER': app.config.get('UPLOAD_FOLDER'),
        'ALLOWED_EXTENSIONS': {'pdf', 'txt'}
    }

def allowed_file(filename):
    """Check if file extension is allowed."""
    config = get_config_values()
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in config['ALLOWED_EXTENSIONS']

@upload_bp.route('/api/parse-report', methods=['POST', 'OPTIONS'])
def parse_report():
    """Upload and parse medical report to extract health metrics."""
    if request.method == 'OPTIONS':
        return '', 200
    
    config = get_config_values()
    
    if 'file' not in request.files:
        return jsonify({"error": "No file provided"}), 400
    
    file = request.files['file']
    if not file or file.filename == '':
        return jsonify({"error": "No file selected"}), 400
    
    filename = secure_filename(file.filename)
    if not filename or not allowed_file(filename):
        return jsonify({"error": "File type not allowed (PDF or TXT only)"}), 400
    
    # Get user_id from request (optional but recommended)
    user_id = request.form.get('user_id')
    if not user_id:
        user_id = request.args.get('user_id')
    
    timestamp = str(int(time.time()))
    temp_filename = f"{timestamp}_{filename}"
    filepath = os.path.join(config['UPLOAD_FOLDER'], temp_filename)
    
    try:
        file.save(filepath)
        from health_risk_engine.pdf_parser import get_pdf_parser
        from health_risk_engine.report_storage import get_report_storage
        
        parser = get_pdf_parser()
        
        if filename.lower().endswith('.pdf'):
            metrics = parser.extract_from_pdf(filepath)
        else:
            with open(filepath, 'r', encoding='utf-8') as f:
                text = f.read()
            metrics = parser.extract_metrics(text)
        
        try:
            os.remove(filepath)
        except:
            pass
        
        if isinstance(metrics, dict) and 'error' in metrics:
            # Save failed extraction record
            if user_id:
                storage = get_report_storage()
                storage.save_document_upload(
                    user_id=user_id,
                    filename=filename,
                    file_type='pdf' if filename.lower().endswith('.pdf') else 'txt',
                    extracted_metrics=None,
                    error_message=metrics.get('error')
                )
            return jsonify(metrics), 400
        
        # ✅ NEW: Save extracted metrics to database
        upload_id = None
        if user_id:
            storage = get_report_storage()
            upload_id = storage.save_document_upload(
                user_id=user_id,
                filename=filename,
                file_type='pdf' if filename.lower().endswith('.pdf') else 'txt',
                extracted_metrics=metrics
            )
            print(f"[OK] Saved document upload {upload_id} for user {user_id}")
        else:
            print(f"[WARN] No user_id provided - upload metrics not persisted to database")
        
        return jsonify({
            "success": True,
            "metrics": metrics,
            "upload_id": upload_id,
            "message": f"Extracted metrics from report"
        })
    except Exception as e:
        try:
            os.remove(filepath)
        except:
            pass
        
        # Save error record if user_id provided
        if user_id:
            try:
                storage = get_report_storage()
                storage.save_document_upload(
                    user_id=user_id,
                    filename=filename,
                    file_type='pdf' if filename.lower().endswith('.pdf') else 'txt',
                    extracted_metrics=None,
                    error_message=str(e)
                )
            except:
                pass
        
        return jsonify({"error": str(e)}), 500

@upload_bp.route('/api/test-upload', methods=['GET', 'POST'])
def test_upload():
    """Test endpoint for upload feature."""
    if request.method == 'GET':
        return jsonify({"status": "upload service ready"})
    return jsonify({"error": "Use POST with file"}), 400
