import os
import sqlite3
from flask import Flask, g, jsonify, redirect, render_template, request, url_for

app = Flask(__name__)
app.config["DB_PATH"] = os.environ.get("DB_PATH", "data/notes.db")
app.config["APP_TITLE"] = os.environ.get("APP_TITLE", "Sagar's new Notes")

@app.context_processor
def inject_title():
    return {"app_title": app.config["APP_TITLE"]}


def get_db():
    if "db" not in g:
        db_path = app.config["DB_PATH"]
        os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
        g.db = sqlite3.connect(db_path)
        g.db.row_factory = sqlite3.Row
        g.db.execute(
            """CREATE TABLE IF NOT EXISTS notes (
                   id INTEGER PRIMARY KEY AUTOINCREMENT,
                   title TEXT NOT NULL,
                   body TEXT,
                   created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
               )"""
        )
    return g.db


@app.teardown_appcontext
def close_db(exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


# ---------- Web UI ----------
@app.route("/")
def index():
    notes = get_db().execute("SELECT * FROM notes ORDER BY id DESC").fetchall()
    return render_template("index.html", notes=notes)


@app.route("/add", methods=["POST"])
def add():
    title = request.form.get("title", "").strip()
    body = request.form.get("body", "").strip()
    if title:
        db = get_db()
        db.execute("INSERT INTO notes (title, body) VALUES (?, ?)", (title, body))
        db.commit()
    return redirect(url_for("index"))


@app.route("/delete/<int:note_id>", methods=["POST"])
def delete(note_id):
    db = get_db()
    db.execute("DELETE FROM notes WHERE id = ?", (note_id,))
    db.commit()
    return redirect(url_for("index"))


# ---------- REST API ----------
@app.route("/api/notes", methods=["GET"])
def api_list():
    rows = get_db().execute("SELECT * FROM notes ORDER BY id DESC").fetchall()
    return jsonify([dict(r) for r in rows])


@app.route("/api/notes", methods=["POST"])
def api_create():
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    if not title:
        return jsonify({"error": "title is required"}), 400
    db = get_db()
    cur = db.execute(
        "INSERT INTO notes (title, body) VALUES (?, ?)", (title, data.get("body", ""))
    )
    db.commit()
    return jsonify({"id": cur.lastrowid, "title": title, "body": data.get("body", "")}), 201


@app.route("/api/notes/<int:note_id>", methods=["DELETE"])
def api_delete(note_id):
    db = get_db()
    cur = db.execute("DELETE FROM notes WHERE id = ?", (note_id,))
    db.commit()
    if cur.rowcount == 0:
        return jsonify({"error": "not found"}), 404
    return "", 204


# ---------- Health check (used by Jenkins after deploy) ----------
@app.route("/health")
def health():
    return jsonify({"status": "ok", "version": os.environ.get("APP_VERSION", "dev")})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
