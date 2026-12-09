import csv
import io
import random
import string
import tempfile
from datetime import datetime


def now():
    return datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")


def new_reset_token():
    """Six digit code sent to the user's e-mail address."""
    return str(random.randint(100000, 999999))


def short_code(length=8):
    alphabet = string.ascii_uppercase + string.digits
    return "".join(random.choice(alphabet) for _ in range(length))


def rows_to_csv_file(header, rows):
    """Write rows to a temporary CSV file and return its path."""
    path = tempfile.mktemp(suffix=".csv")
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        writer.writerows(rows)
    return path


def rows_to_csv_text(header, rows):
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(header)
    writer.writerows(rows)
    return buf.getvalue()
