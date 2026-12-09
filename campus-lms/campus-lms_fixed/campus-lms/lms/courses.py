import ipaddress
import socket
from urllib.parse import urlparse

import requests
import yaml
from flask import (Blueprint, abort, flash, g, redirect, render_template,
                   request, url_for)

from .auth import login_required, role_required
from .db import get_db
from .utils import now

bp = Blueprint("courses", __name__, url_prefix="/courses")

MAX_SYLLABUS_BYTES = 1024 * 1024


def fetch_syllabus(url):
    """Download a syllabus from a public https URL (SSRF-restricted).

    Only https is allowed, every address the host resolves to must be public,
    redirects are not followed, certificates are verified and the size is
    capped. A DNS answer that changes between this check and the request
    (rebinding) is a residual risk; use an allow-list of hosts in production.
    """
    parts = urlparse(url)
    if parts.scheme != "https" or not parts.hostname:
        raise ValueError("Only https:// links are allowed.")
    port = parts.port or 443
    for info in socket.getaddrinfo(parts.hostname, port, proto=socket.IPPROTO_TCP):
        address = ipaddress.ip_address(info[4][0])
        if not address.is_global:
            raise ValueError("That address is not allowed.")
    with requests.get(url, timeout=10, allow_redirects=False, stream=True) as resp:
        resp.raise_for_status()
        raw = resp.raw.read(MAX_SYLLABUS_BYTES + 1, decode_content=True)
    if len(raw) > MAX_SYLLABUS_BYTES:
        raise ValueError("Syllabus is too large.")
    return raw.decode("utf-8")


@bp.route("/")
@login_required
def index():
    q = request.args.get("q", "").strip()
    db = get_db()
    if q:
        pattern = "%" + q + "%"
        courses = db.execute(
            "SELECT c.id, c.code, c.title, u.full_name AS teacher FROM courses c "
            "JOIN users u ON u.id = c.teacher_id "
            "WHERE c.title LIKE ? OR c.code LIKE ? "
            "ORDER BY c.code",
            (pattern, pattern),
        ).fetchall()
    else:
        courses = db.execute(
            "SELECT c.id, c.code, c.title, u.full_name AS teacher FROM courses c "
            "JOIN users u ON u.id = c.teacher_id ORDER BY c.code"
        ).fetchall()
    return render_template("courses.html", courses=courses, q=q)


@bp.route("/<int:course_id>")
@login_required
def detail(course_id):
    db = get_db()
    course = db.execute(
        "SELECT c.*, u.full_name AS teacher FROM courses c "
        "JOIN users u ON u.id = c.teacher_id WHERE c.id = ?",
        (course_id,),
    ).fetchone()
    if course is None:
        abort(404)
    enrolled = db.execute(
        "SELECT 1 FROM enrollments WHERE student_id = ? AND course_id = ?",
        (g.user["id"], course_id),
    ).fetchone()
    assignments = db.execute(
        "SELECT * FROM assignments WHERE course_id = ? ORDER BY due_date",
        (course_id,),
    ).fetchall()
    announcements = db.execute(
        "SELECT a.*, u.full_name AS author FROM announcements a "
        "JOIN users u ON u.id = a.author_id WHERE a.course_id = ? "
        "ORDER BY a.created_at DESC",
        (course_id,),
    ).fetchall()
    return render_template(
        "course_detail.html",
        course=course,
        enrolled=bool(enrolled),
        assignments=assignments,
        announcements=announcements,
    )


@bp.route("/<int:course_id>/enroll", methods=("POST",))
@role_required("student")
def enroll(course_id):
    db = get_db()
    db.execute(
        "INSERT OR IGNORE INTO enrollments (student_id, course_id) VALUES (?, ?)",
        (g.user["id"], course_id),
    )
    db.commit()
    flash("You are now enrolled.")
    return redirect(url_for("courses.detail", course_id=course_id))


@bp.route("/<int:course_id>/announce", methods=("POST",))
@role_required("teacher", "admin")
def announce(course_id):
    db = get_db()
    db.execute(
        "INSERT INTO announcements (course_id, author_id, title, body, created_at) "
        "VALUES (?, ?, ?, ?, ?)",
        (course_id, g.user["id"], request.form["title"], request.form["body"], now()),
    )
    db.commit()
    return redirect(url_for("courses.detail", course_id=course_id))


def _create_course_from_data(data, teacher_id):
    db = get_db()
    cur = db.execute(
        "INSERT INTO courses (code, title, description, teacher_id) VALUES (?, ?, ?, ?)",
        (data["code"], data["title"], data.get("description", ""), teacher_id),
    )
    course_id = cur.lastrowid
    for item in data.get("assignments", []):
        db.execute(
            "INSERT INTO assignments (course_id, title, due_date, max_points) "
            "VALUES (?, ?, ?, ?)",
            (course_id, item["title"], item.get("due"), item.get("points", 100)),
        )
    db.commit()
    return course_id


@bp.route("/import", methods=("GET", "POST"))
@role_required("teacher", "admin")
def import_course():
    if request.method == "POST":
        source = request.form.get("source", "file")
        try:
            if source == "url":
                raw = fetch_syllabus(request.form["url"].strip())
            else:
                raw = request.files["syllabus"].read().decode("utf-8")
            data = yaml.safe_load(raw)
            course_id = _create_course_from_data(data, g.user["id"])
        except Exception as exc:  # noqa: BLE001
            flash("Could not import syllabus: %s" % exc)
        else:
            return redirect(url_for("courses.detail", course_id=course_id))
    return render_template("import.html")
