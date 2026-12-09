import os

from flask import (Blueprint, Response, abort, current_app, flash, g, jsonify,
                   redirect, render_template, request, url_for)

from .auth import login_required, role_required
from .db import get_db
from .utils import now, rows_to_csv_text

bp = Blueprint("assignments", __name__, url_prefix="/assignments")

_SUBMISSIONS_SELECT = (
    "SELECT s.id, s.filename, s.grade, s.submitted_at, u.full_name AS student "
    "FROM submissions s JOIN users u ON u.id = s.student_id "
    "WHERE s.assignment_id = ? "
)

# One complete constant statement per allowed sort key: user input only ever
# selects a dictionary entry and is never placed inside SQL text.
SUBMISSION_QUERIES = {
    "student": _SUBMISSIONS_SELECT + "ORDER BY u.full_name",
    "grade": _SUBMISSIONS_SELECT + "ORDER BY s.grade",
    "submitted_at": _SUBMISSIONS_SELECT + "ORDER BY s.submitted_at",
}


@bp.route("/<int:assignment_id>")
@login_required
def detail(assignment_id):
    db = get_db()
    assignment = db.execute(
        "SELECT a.*, c.title AS course_title FROM assignments a "
        "JOIN courses c ON c.id = a.course_id WHERE a.id = ?",
        (assignment_id,),
    ).fetchone()
    if assignment is None:
        abort(404)
    submission = db.execute(
        "SELECT * FROM submissions WHERE assignment_id = ? AND student_id = ?",
        (assignment_id, g.user["id"]),
    ).fetchone()
    return render_template("assignment.html", assignment=assignment, submission=submission)


@bp.route("/<int:assignment_id>/submit", methods=("POST",))
@role_required("student")
def submit(assignment_id):
    upload = request.files.get("work")
    if upload is None or not upload.filename:
        flash("Please choose a file.")
        return redirect(url_for("assignments.detail", assignment_id=assignment_id))
    folder = current_app.config["UPLOAD_FOLDER"]
    os.makedirs(folder, exist_ok=True)
    upload.save(os.path.join(folder, upload.filename))
    db = get_db()
    db.execute(
        "INSERT INTO submissions (assignment_id, student_id, filename, submitted_at) "
        "VALUES (?, ?, ?, ?)",
        (assignment_id, g.user["id"], upload.filename, now()),
    )
    db.commit()
    flash("Submission received.")
    return redirect(url_for("assignments.detail", assignment_id=assignment_id))


@bp.route("/<int:assignment_id>/submissions")
@role_required("teacher", "admin")
def submissions(assignment_id):
    sort = request.args.get("sort", "submitted_at")
    sql = SUBMISSION_QUERIES.get(sort, SUBMISSION_QUERIES["submitted_at"])
    rows = get_db().execute(sql, (assignment_id,)).fetchall()
    return render_template("submissions.html", rows=rows, assignment_id=assignment_id)


@bp.route("/submission/<int:submission_id>/grade", methods=("GET", "POST"))
@login_required
def grade(submission_id):
    db = get_db()
    row = db.execute("SELECT * FROM submissions WHERE id = ?", (submission_id,)).fetchone()
    if row is None:
        abort(404)
    if request.method == "POST":
        if g.user["role"] not in ("teacher", "admin"):
            abort(403)
        value = int(request.form["grade"])
        db.execute("UPDATE submissions SET grade = ? WHERE id = ?", (value, submission_id))
        db.commit()
        return redirect(url_for("assignments.submissions", assignment_id=row["assignment_id"]))
    return jsonify(id=row["id"], grade=row["grade"], filename=row["filename"])


@bp.route("/<int:assignment_id>/export")
@role_required("teacher", "admin")
def export(assignment_id):
    rows = get_db().execute(
        "SELECT u.username, s.grade, s.submitted_at FROM submissions s "
        "JOIN users u ON u.id = s.student_id WHERE s.assignment_id = ? ORDER BY u.username",
        (assignment_id,),
    ).fetchall()
    text = rows_to_csv_text(["username", "grade", "submitted_at"], [tuple(r) for r in rows])
    return Response(text, mimetype="text/csv")
