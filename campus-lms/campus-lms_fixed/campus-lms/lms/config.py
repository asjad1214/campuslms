import os
import secrets

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


class Config:
    # Set SECRET_KEY in the environment for stable sessions. Without it a random
    # key is generated at start-up (sessions are lost on restart).
    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    DATABASE = os.environ.get("LMS_DB", os.path.join(BASE_DIR, "instance", "lms.db"))
    UPLOAD_FOLDER = os.environ.get("LMS_UPLOADS", os.path.join(BASE_DIR, "uploads"))
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024

    # Outgoing mail for assignment notifications
    SMTP_HOST = os.environ.get("SMTP_HOST", "smtp.campus-mail.example")
    SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
    SMTP_USER = os.environ.get("SMTP_USER", "lms-notifier")
    SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD")

    # Object storage for lecture recordings (credentials from the environment)
    AWS_REGION = os.environ.get("AWS_REGION", "eu-west-1")
    AWS_ACCESS_KEY_ID = os.environ.get("AWS_ACCESS_KEY_ID")
    AWS_SECRET_ACCESS_KEY = os.environ.get("AWS_SECRET_ACCESS_KEY")
    RECORDINGS_BUCKET = os.environ.get("RECORDINGS_BUCKET", "campus-lms-recordings")
