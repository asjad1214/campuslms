import functools
from urllib.parse import urlparse

from flask import (Blueprint, flash, g, redirect, render_template, request,
                   session, url_for)

from werkzeug.security import check_password_hash, generate_password_hash

from .db import get_db
from .utils import new_reset_token, now

bp = Blueprint("auth", __name__, url_prefix="/auth")


def hash_password(password):
    """Salted, slow password hash (Werkzeug scrypt by default)."""
    return generate_password_hash(password)


def verify_password(stored_hash, password):
    return check_password_hash(stored_hash, password)


def safe_next(target):
    """Return target only if it is a local path; otherwise None."""
    if not target or not target.startswith("/") or target.startswith(("//", "/\\")):
        return None
    parts = urlparse(target)
    if parts.scheme or parts.netloc:
        return None
    return target


def login_required(view):
    @functools.wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)

    return wrapped


def role_required(*roles):
    def decorator(view):
        @functools.wraps(view)
        def wrapped(*args, **kwargs):
            if g.user is None:
                return redirect(url_for("auth.login", next=request.path))
            if g.user["role"] not in roles:
                return "Forbidden", 403
            return view(*args, **kwargs)

        return wrapped

    return decorator


@bp.before_app_request
def load_user():
    user_id = session.get("user_id")
    if user_id is None:
        g.user = None
    else:
        g.user = get_db().execute(
            "SELECT id, username, email, full_name, role FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()


@bp.route("/register", methods=("GET", "POST"))
def register():
    if request.method == "POST":
        username = request.form["username"].strip()
        email = request.form["email"].strip()
        full_name = request.form["full_name"].strip()
        password = request.form["password"]
        db = get_db()
        error = None
        if not username or not password:
            error = "Username and password are required."
        elif len(password) < 6:
            error = "Password must be at least 6 characters."
        elif db.execute("SELECT 1 FROM users WHERE username = ?", (username,)).fetchone():
            error = "That username is already taken."
        if error is None:
            db.execute(
                "INSERT INTO users (username, email, password, full_name, role) "
                "VALUES (?, ?, ?, ?, 'student')",
                (username, email, hash_password(password), full_name),
            )
            db.commit()
            return redirect(url_for("auth.login"))
        flash(error)
    return render_template("register.html")


@bp.route("/login", methods=("GET", "POST"))
def login():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]
        user = get_db().execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()
        if user is None or not verify_password(user["password"], password):
            flash("Incorrect username or password.")
        else:
            session.clear()
            session["user_id"] = user["id"]
            return redirect(safe_next(request.args.get("next")) or url_for("courses.index"))
    return render_template("login.html")


@bp.route("/logout", methods=("POST",))
def logout():
    session.clear()
    return redirect(url_for("index"))


@bp.route("/forgot", methods=("GET", "POST"))
def forgot():
    if request.method == "POST":
        email = request.form["email"].strip()
        db = get_db()
        user = db.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        if user:
            token = new_reset_token()
            db.execute(
                "INSERT INTO password_resets (user_id, token, created_at) VALUES (?, ?, ?)",
                (user["id"], token, now()),
            )
            db.commit()
        flash("If that address is registered, a reset code has been sent.")
    return render_template("forgot.html")


@bp.route("/reset", methods=("GET", "POST"))
def reset():
    if request.method == "POST":
        token = request.form["token"].strip()
        new_password = request.form["password"]
        db = get_db()
        row = db.execute(
            "SELECT user_id FROM password_resets WHERE token = ? ORDER BY created_at DESC",
            (token,),
        ).fetchone()
        if row is None or len(new_password) < 6:
            flash("Invalid code or password too short.")
        else:
            db.execute(
                "UPDATE users SET password = ? WHERE id = ?",
                (hash_password(new_password), row["user_id"]),
            )
            db.execute("DELETE FROM password_resets WHERE user_id = ?", (row["user_id"],))
            db.commit()
            flash("Password updated. You can sign in now.")
            return redirect(url_for("auth.login"))
    return render_template("reset.html")
