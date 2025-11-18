import os
import time
from datetime import datetime
from pathlib import Path
from flask import Flask, request, jsonify, render_template, send_from_directory, abort
from werkzeug.utils import secure_filename

# --- CONFIG ---
BASE_DIR = Path(__file__).resolve().parent
UPLOAD_FOLDER = BASE_DIR / "uploads"
UPLOAD_FOLDER.mkdir(exist_ok=True)
MAX_CONTENT_LENGTH = 200 * 1024 * 1024  # 200 MB upload limit (adjust if needed)

ALLOWED_EXTENSIONS = None  # set like {"png","jpg","pdf","txt"} to restrict

# --- APP ---
app = Flask(__name__, template_folder="templates")
app.config["UPLOAD_FOLDER"] = str(UPLOAD_FOLDER)
app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_LENGTH


def allowed_file(filename):
    if ALLOWED_EXTENSIONS is None:
        return True
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route("/", methods=["GET"])
def index():
    return render_template("index.html")


@app.route("/upload", methods=["POST"])
def upload():
    if "file" not in request.files:
        return jsonify({"success": False, "error": "No file part"}), 400

    files = request.files.getlist("file")
    saved = []

    for f in files:
        if f.filename == "":
            continue
        original = f.filename
        safe = secure_filename(original)
        if not safe:
            continue
        dest = UPLOAD_FOLDER / safe

        # avoid overwrite
        if dest.exists():
            stem = dest.stem
            suff = dest.suffix
            ts = int(time.time())
            safe = f"{stem}_{ts}{suff}"
            dest = UPLOAD_FOLDER / safe

        try:
            f.save(dest)
        except Exception as e:
            return jsonify({"success": False, "error": str(e)}), 500

        stat = dest.stat()
        saved.append({
            "original_name": original,
            "stored_name": safe,
            "size": stat.st_size,
            "mtime": datetime.fromtimestamp(stat.st_mtime).isoformat()
        })

    if not saved:
        return jsonify({"success": False, "error": "No files saved"}), 400
    return jsonify({"success": True, "files": saved}), 201


@app.route("/files", methods=["GET"])
def list_files():
    files = []
    for p in sorted(UPLOAD_FOLDER.iterdir(), key=lambda x: x.stat().st_mtime, reverse=True):
        if p.is_file():
            files.append({
                "original_name": p.name,
                "stored_name": p.name,
                "size": p.stat().st_size,
                "mtime": datetime.fromtimestamp(p.stat().st_mtime).isoformat()
            })
    return jsonify({"files": files})


@app.route("/download/<path:stored_name>", methods=["GET"])
def download_file(stored_name):
    safe = secure_filename(stored_name)
    if not safe:
        abort(404)
    fpath = UPLOAD_FOLDER / safe
    if not fpath.exists() or not fpath.is_file():
        abort(404)
    return send_from_directory(app.config["UPLOAD_FOLDER"], safe, as_attachment=True)


@app.route("/raw/<path:stored_name>", methods=["GET"])
def raw_file(stored_name):
    # serve inline (preview in browser) — images, pdfs, text
    safe = secure_filename(stored_name)
    if not safe:
        abort(404)
    fpath = UPLOAD_FOLDER / safe
    if not fpath.exists() or not fpath.is_file():
        abort(404)
    return send_from_directory(app.config["UPLOAD_FOLDER"], safe, as_attachment=False)


@app.route("/delete/<path:stored_name>", methods=["DELETE"])
def delete_file(stored_name):
    safe = secure_filename(stored_name)
    if not safe:
        return jsonify({"deleted": False, "error": "invalid name"}), 400
    fpath = UPLOAD_FOLDER / safe
    if not fpath.exists() or not fpath.is_file():
        return jsonify({"deleted": False, "error": "file not found"}), 404
    try:
        fpath.unlink()
        return jsonify({"deleted": True}), 200
    except Exception as e:
        return jsonify({"deleted": False, "error": str(e)}), 500


if __name__ == "__main__":
    # For development only. Use host="0.0.0.0" if you want to access from other machines.
    app.run(debug=True, port=5000)
