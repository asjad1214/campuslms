# Campus LMS

A small learning management system built with Flask and SQLite. Students browse and enroll in courses, hand in assignments and read announcements; teachers post announcements, import syllabi and grade work; admins manage users.

> **Security notice:** this project is a deliberately insecure demo application used as a test target for security scanners. Its weaknesses are intentional. Do not deploy it, expose it to a network, or reuse any of its code in a real system. All keys, tokens and passwords in the repository are fake.

## Features

- Registration, login and password reset by e-mailed code
- Course catalogue with search, enrollment and per-course announcements
- Assignment upload for students, submission list, grading and CSV export for teachers
- YAML syllabus import (file or link)
- Admin dashboard with user management and a mail-server check
- Per-user display preferences

## Running locally

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python scripts/seed.py
python run.py
```

Open http://127.0.0.1:5000. Sample accounts created by the seed script:

| Role    | Username | Password   |
|---------|----------|------------|
| Admin   | admin    | admin2024  |
| Teacher | drkhan   | teach1234  |
| Student | sara     | student123 |

## Tests

```bash
pytest
```

## Front-end packages

`package.json` lists the JavaScript helpers used by the course pages. There is no build step yet.

## Docker

```bash
docker build -t campus-lms .
docker run -p 5000:5000 campus-lms
```

## Project layout

```
lms/            application package (blueprints, templates, static files)
scripts/        seed and deployment helpers
tests/          pytest suite
schema.sql      database schema
run.py          development entry point
```
