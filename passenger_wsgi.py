"""cPanel Passenger WSGI entry point for the FastAPI application.

Set the cPanel Python application root to the repository root and the
startup file to passenger_wsgi.py. Passenger imports the WSGI callable
named application from this module.
"""
from pathlib import Path
import sys

REPOSITORY_ROOT = Path(__file__).resolve().parent
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from a2wsgi import ASGIMiddleware  # noqa: E402
from backend.app.main import app  # noqa: E402

application = ASGIMiddleware(app)
