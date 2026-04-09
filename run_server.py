#!/usr/bin/env python
"""
Serve Flask app with Gunicorn WSGI server (production-ready).
This bypasses the Werkzeug development server routing issues.
"""

if __name__ == '__main__':
    import subprocess
    import sys
    subprocess.run([
        sys.executable, '-m', 'gunicorn',
        '--bind', '0.0.0.0:5000',
        '--workers', '1',
        '--timeout', '120',
        'backend.app:app'
    ])

