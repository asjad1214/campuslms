import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from lms import create_app
from lms.auth import hash_password
from lms.db import get_db, init_db


@pytest.fixture()
def client(tmp_path):
    app = create_app({
        "TESTING": True,
        "DATABASE": str(tmp_path / "test.db"),
        "UPLOAD_FOLDER": str(tmp_path / "uploads"),
    })
    with app.app_context():
        init_db()
        db = get_db()
        db.execute(
            "INSERT INTO users (username, email, password, full_name, role) VALUES (?,?,?,?,?)",
            ("t1", "t1@x.example", hash_password("teach1234"), "Teacher One", "teacher"),
        )
        db.execute(
            "INSERT INTO users (username, email, password, full_name, role) VALUES (?,?,?,?,?)",
            ("s1", "s1@x.example", hash_password("student123"), "Student One", "student"),
        )
        db.execute("INSERT INTO courses (code, title, description, teacher_id) VALUES ('CS1','Intro','d',1)")
        db.execute("INSERT INTO assignments (course_id, title, due_date) VALUES (1,'Lab 1','2026-01-01')")
        db.commit()
    return app.test_client()


def login(client, user, pw):
    return client.post("/auth/login", data={"username": user, "password": pw})


def test_login_required(client):
    assert client.get("/courses/").status_code == 302


def test_login_and_course_list(client):
    assert login(client, "s1", "student123").status_code == 302
    page = client.get("/courses/")
    assert b"Intro" in page.data


def test_wrong_password(client):
    resp = login(client, "s1", "nope-nope")
    assert b"Incorrect username or password" in resp.data


def test_search_and_enroll(client):
    login(client, "s1", "student123")
    assert b"Intro" in client.get("/courses/?q=Intro").data
    assert client.post("/courses/1/enroll").status_code == 302


def test_student_cannot_post_announcement(client):
    login(client, "s1", "student123")
    assert client.post("/courses/1/announce", data={"title": "a", "body": "b"}).status_code == 403


def test_submit_and_grade(client, tmp_path):
    import io
    login(client, "s1", "student123")
    resp = client.post(
        "/assignments/1/submit",
        data={"work": (io.BytesIO(b"print('hi')"), "lab1.py")},
        content_type="multipart/form-data",
    )
    assert resp.status_code == 302
    client.post("/auth/logout")
    login(client, "t1", "teach1234")
    assert b"lab1.py" in client.get("/assignments/1/submissions").data
    assert client.post("/assignments/submission/1/grade", data={"grade": "18"}).status_code == 302
