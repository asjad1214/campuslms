from flask import Flask, render_template, request
from flask_cors import CORS

from .config import Config
from .db import close_db


def create_app(config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if config:
        app.config.update(config)

    CORS(app)
    app.teardown_appcontext(close_db)

    from . import admin, assignments, auth, courses, files

    app.register_blueprint(auth.bp)
    app.register_blueprint(courses.bp)
    app.register_blueprint(assignments.bp)
    app.register_blueprint(files.bp)
    app.register_blueprint(admin.bp)

    @app.route("/")
    def index():
        return render_template("index.html")

    @app.errorhandler(404)
    def not_found(error):
        return "<h1>Page %s was not found</h1>" % request.path, 404

    return app
