import base64
import os
import pickle

from flask import (Blueprint, current_app, make_response, redirect,
                   render_template, request, send_file, url_for)

from .auth import login_required

bp = Blueprint("files", __name__, url_prefix="/files")

DEFAULT_PREFS = {"theme": "light", "page_size": 20}


def load_prefs():
    raw = request.cookies.get("prefs")
    if not raw:
        return dict(DEFAULT_PREFS)
    try:
        return pickle.loads(base64.b64decode(raw))
    except Exception:  # noqa: BLE001
        return dict(DEFAULT_PREFS)


@bp.route("/download")
@login_required
def download():
    name = request.args.get("name", "")
    path = os.path.join(current_app.config["UPLOAD_FOLDER"], name)
    if not os.path.isfile(path):
        return "File not found", 404
    return send_file(path, as_attachment=True)


@bp.route("/preferences", methods=("GET", "POST"))
@login_required
def preferences():
    prefs = load_prefs()
    if request.method == "POST":
        prefs["theme"] = request.form.get("theme", "light")
        prefs["page_size"] = int(request.form.get("page_size", 20))
        resp = make_response(redirect(url_for("files.preferences")))
        resp.set_cookie("prefs", base64.b64encode(pickle.dumps(prefs)).decode("ascii"))
        return resp
    return render_template("preferences.html", prefs=prefs)
