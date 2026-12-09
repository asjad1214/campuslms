"""Regression tests for the Critical/High security fixes."""
import io
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from lms import create_app
from lms.auth import hash_password, safe_next, verify_password
from lms.courses import fetch_syllabus
from lms.db import get_db, init_db


@pytest.fixture()
def app(tmp_path):
    app = create_app({
        "TESTING": True,
        "DATABASE": str(tmp_path / "t.db"),
        "UPLOAD_FOLDER": str(tmp_path / "up"),
    })
    with app.app_context():
        init_db()
        db = get_db()
        for name, role in (("admin1", "admin"), ("t1", "teacher"), ("s1", "student")):
            db.execute(
                "INSERT INTO users (username, email, password, full_name, role) "
                "VALUES (?,?,?,?,?)",
                (name, name + "@x.example", hash_password("pass1234"), name, role),
            )
        db.execute("INSERT INTO courses (code, title, description, teacher_id) "
                   "VALUES ('CS1','Intro','d',2)")
        db.execute("INSERT INTO assignments (course_id, title, due_date) "
                   "VALUES (1,'Lab 1','2026-01-01')")
        db.commit()
    return app


def login(client, user, next_url=None):
    url = "/auth/login" + ("?next=" + next_url if next_url else "")
    return client.post(url, data={"username": user, "password": "pass1234"})


def test_search_is_not_sql_injectable(app):
    client = app.test_client()
    login(client, "s1")
    # Matches every row if the quote breaks out of the string literal.
    resp = client.get("/courses/", query_string={"q": "zzz%' OR 1=1 --"})
    assert b"Intro" not in resp.data


def test_submission_sort_cannot_inject_sql(app):
    client = app.test_client()
    login(client, "t1")
    ok = client.get("/assignments/1/submissions?sort=grade")
    bad = client.get("/assignments/1/submissions?sort=no_such_column")
    assert ok.status_code == 200
    assert bad.status_code == 200  # unknown key: default order, no SQL error


def test_admin_mail_check_rejects_shell_metacharacters(app, tmp_path):
    client = app.test_client()
    login(client, "admin1")
    marker = tmp_path / "pwned"
    resp = client.post("/admin/mail-check", data={"host": "127.0.0.1; touch %s" % marker})
    assert resp.status_code == 400
    assert not marker.exists()
    resp = client.post("/admin/mail-check", data={"host": "-f"})
    assert resp.status_code == 400


def test_passwords_are_salted_and_verified():
    h1, h2 = hash_password("secret123"), hash_password("secret123")
    assert h1 != h2
    assert not (len(h1) == 32 and all(c in "0123456789abcdef" for c in h1))
    assert verify_password(h1, "secret123")
    assert not verify_password(h1, "wrong")


@pytest.mark.parametrize("target", [
    "https://evil.example/x", "//evil.example/x", "/\\evil.example", "javascript:alert(1)", "",
])
def test_safe_next_rejects_external_targets(target):
    assert safe_next(target) is None


def test_safe_next_allows_local_path():
    assert safe_next("/courses/1") == "/courses/1"


def test_login_does_not_redirect_off_site(app):
    client = app.test_client()
    resp = login(client, "s1", next_url="https://evil.example/")
    assert resp.status_code == 302
    assert "evil.example" not in resp.headers["Location"]


@pytest.mark.parametrize("url", [
    "http://example.com/s.yaml",
    "https://127.0.0.1/s.yaml",
    "https://169.254.169.254/latest/meta-data/",
    "https://localhost/s.yaml",
    "file:///etc/passwd",
])
def test_fetch_syllabus_blocks_non_public_or_non_https(url):
    with pytest.raises(ValueError):
        fetch_syllabus(url)


def test_import_does_not_execute_yaml_tags(app, tmp_path):
    client = app.test_client()
    login(client, "t1")
    marker = tmp_path / "yaml_pwned"
    payload = ("!!python/object/apply:os.system ['touch %s']" % marker).encode()
    client.post(
        "/courses/import",
        data={"source": "file", "syllabus": (io.BytesIO(payload), "s.yaml")},
        content_type="multipart/form-data",
    )
    assert not marker.exists()
