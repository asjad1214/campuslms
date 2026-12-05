import os
import sqlite3

from flask import current_app, g


def get_db():
    if "db" not in g:
        os.makedirs(os.path.dirname(current_app.config["DATABASE"]), exist_ok=True)
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
    return g.db


def close_db(exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    schema = os.path.join(os.path.dirname(__file__), "..", "schema.sql")
    with open(schema, encoding="utf-8") as fh:
        db.executescript(fh.read())
    db.commit()
