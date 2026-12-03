"""Production entry point for Gunicorn. VAmPI code is not modified."""
import os
import sys
import types

# Refuse to start without a secret key
if not os.getenv("SECRET_KEY"):
    raise RuntimeError("SECRET_KEY environment variable is required")

# VAmPI models import `vuln` and `alive` from app.py, which causes a circular
# import under Gunicorn. We provide them here, read from the same env vars.
_app_settings = types.ModuleType("app")
_app_settings.vuln = int(os.getenv("vulnerable", 1))
_app_settings.alive = int(os.getenv("tokentimetolive", 60))
sys.modules["app"] = _app_settings

from config import vuln_app  # noqa: E402

application = vuln_app.app
