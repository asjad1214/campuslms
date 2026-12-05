import os

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "campus-lms-dev-key-2024")
    DATABASE = os.environ.get("LMS_DB", os.path.join(BASE_DIR, "instance", "lms.db"))
    UPLOAD_FOLDER = os.environ.get("LMS_UPLOADS", os.path.join(BASE_DIR, "uploads"))
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024

    # Outgoing mail for assignment notifications
    SMTP_HOST = "smtp.campus-mail.example"
    SMTP_PORT = 587
    SMTP_USER = "lms-notifier"
    SMTP_PASSWORD = "Notify#Campus2024!"

    # Object storage for lecture recordings
    AWS_REGION = "eu-west-1"
    AWS_ACCESS_KEY_ID = "AKIA5Q9I8YC48LSUGOD0"
    AWS_SECRET_ACCESS_KEY = "KhBHWknWOMvw4GObfHb3Ldl8EX/dZFAddCEkPvGj"
    RECORDINGS_BUCKET = "campus-lms-recordings"
