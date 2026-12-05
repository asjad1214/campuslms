"""Create the database and add a few sample accounts and courses."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from lms import create_app
from lms.auth import hash_password
from lms.db import get_db, init_db

USERS = [
    ("admin", "admin@campus.example", "Site Administrator", "admin", "admin2024"),
    ("drkhan", "khan@campus.example", "Dr. Amna Khan", "teacher", "teach1234"),
    ("mrahmed", "ahmed@campus.example", "Mr. Bilal Ahmed", "teacher", "teach5678"),
    ("sara", "sara@campus.example", "Sara Malik", "student", "student123"),
    ("omar", "omar@campus.example", "Omar Farooq", "student", "student456"),
]

COURSES = [
    ("CS101", "Introduction to Programming", "Fundamentals of programming in Python.", "drkhan"),
    ("CS240", "Databases", "Relational modelling, SQL and transactions.", "drkhan"),
    ("MA110", "Discrete Mathematics", "Logic, sets, graphs and counting.", "mrahmed"),
]

ASSIGNMENTS = [
    ("CS101", "Lab 1: Hello, Python", "2026-02-10", 20),
    ("CS101", "Project 1: Text adventure", "2026-03-05", 100),
    ("CS240", "ER diagram exercise", "2026-02-24", 50),
    ("MA110", "Problem set 1", "2026-02-17", 40),
]


def main():
    app = create_app()
    with app.app_context():
        init_db()
        db = get_db()
        ids = {}
        for username, email, name, role, password in USERS:
            db.execute(
                "INSERT OR IGNORE INTO users (username, email, password, full_name, role) "
                "VALUES (?, ?, ?, ?, ?)",
                (username, email, hash_password(password), name, role),
            )
            ids[username] = db.execute(
                "SELECT id FROM users WHERE username = ?", (username,)
            ).fetchone()[0]
        course_ids = {}
        for code, title, desc, teacher in COURSES:
            cur = db.execute(
                "INSERT INTO courses (code, title, description, teacher_id) VALUES (?, ?, ?, ?)",
                (code, title, desc, ids[teacher]),
            )
            course_ids[code] = cur.lastrowid
        for code, title, due, points in ASSIGNMENTS:
            db.execute(
                "INSERT INTO assignments (course_id, title, due_date, max_points) VALUES (?, ?, ?, ?)",
                (course_ids[code], title, due, points),
            )
        for student in ("sara", "omar"):
            db.execute(
                "INSERT OR IGNORE INTO enrollments (student_id, course_id) VALUES (?, ?)",
                (ids[student], course_ids["CS101"]),
            )
        db.commit()
    print("Database ready.")


if __name__ == "__main__":
    main()
