import os
import sys

# Ensure backend app is importable
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# Set test environment before importing app
os.environ.setdefault("SECRET_KEY", "test-secret-key-ci-only")
os.environ.setdefault("DATABASE_URL", "sqlite:///./test_vmail.db")
os.environ.setdefault("SMTP_USERNAME", "")
os.environ.setdefault("SMTP_PASSWORD", "")
os.environ.setdefault("OPENAI_API_KEY", "")
os.environ.setdefault("FACE_LIVENESS_ENABLED", "false")
