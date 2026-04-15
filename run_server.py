#!/usr/bin/env python
"""Cross-platform backend launcher for local development and production-like runs."""

from __future__ import annotations

import os
import platform
import subprocess
import sys


ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.join(ROOT_DIR, 'backend')

# backend/app.py imports modules as top-level (e.g. health_risk_engine), so ensure
# backend/ is on sys.path regardless of where launcher is executed from.
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)


def run_windows_flask_server() -> int:
    """Run Flask app directly on Windows (Gunicorn is not supported)."""
    from backend.app import app

    print("[INFO] Windows detected. Starting Flask development server on http://127.0.0.1:5000")
    app.run(host='0.0.0.0', port=5000, debug=False, use_reloader=False)
    return 0


def run_gunicorn_server() -> int:
    """Run app with Gunicorn on Unix-like systems."""
    cmd = [
        sys.executable,
        '-m',
        'gunicorn',
        '--bind',
        '0.0.0.0:5000',
        '--workers',
        os.environ.get('GUNICORN_WORKERS', '1'),
        '--timeout',
        os.environ.get('GUNICORN_TIMEOUT', '120'),
        'backend.app:app',
    ]
    print("[INFO] Starting Gunicorn on http://127.0.0.1:5000")
    return subprocess.run(cmd, check=False).returncode


if __name__ == '__main__':
    if platform.system().lower().startswith('win'):
        raise SystemExit(run_windows_flask_server())
    raise SystemExit(run_gunicorn_server())

