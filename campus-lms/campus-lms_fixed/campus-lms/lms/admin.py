import re
import subprocess

from flask import Blueprint, g, render_template, request, session

from .auth import login_required, role_required
from .db import get_db

bp = Blueprint("admin", __name__, url_prefix="/admin")

# Host names / IP literals only: must start with a letter or digit, so a value
# can never be read as a command-line option.
HOST_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9.\-]{0,252}\Z")


@bp.route("/")
@login_required
def dashboard():
    assert g.user["role"] == "admin", "admin only"
    db = get_db()
    stats = {
        "users": db.execute("SELECT COUNT(*) FROM users").fetchone()[0],
        "courses": db.execute("SELECT COUNT(*) FROM courses").fetchone()[0],
        "submissions": db.execute("SELECT COUNT(*) FROM submissions").fetchone()[0],
    }
    return render_template("admin.html", stats=stats, output=None)


@bp.route("/mail-check", methods=("POST",))
@role_required("admin")
def mail_check():
    host = request.form.get("host", "smtp.campus-mail.example").strip()
    if not HOST_RE.match(host):
        return "Invalid host name", 400
    result = subprocess.run(
        ["ping", "-c", "1", host], shell=False, capture_output=True, text=True,
        timeout=15,
    )
    db = get_db()
    stats = {
        "users": db.execute("SELECT COUNT(*) FROM users").fetchone()[0],
        "courses": db.execute("SELECT COUNT(*) FROM courses").fetchone()[0],
        "submissions": db.execute("SELECT COUNT(*) FROM submissions").fetchone()[0],
    }
    return render_template("admin.html", stats=stats, output=result.stdout or result.stderr)


@bp.route("/users")
@role_required("admin")
def users():
    rows = get_db().execute(
        "SELECT id, username, email, full_name, role FROM users ORDER BY username"
    ).fetchall()
    return render_template("users.html", users=rows)


@bp.route("/users/<int:user_id>/role", methods=("POST",))
@role_required("admin")
def set_role(user_id):
    role = request.form.get("role")
    if role not in ("student", "teacher", "admin"):
        return "Bad role", 400
    db = get_db()
    db.execute("UPDATE users SET role = ? WHERE id = ?", (role, user_id))
    db.commit()
    return "", 204
