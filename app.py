import os
import re
import sqlite3
from contextlib import closing
from pathlib import Path

from flask import (
    Flask,
    render_template,
    request,
    jsonify,
    session,
    redirect,
    url_for,
    send_from_directory,
)
from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = Path(__file__).resolve().parent
DATABASE = BASE_DIR / "factoryiq.db"
EMAIL_PATTERN = re.compile(r"^[^@\s]+@(?:[A-Za-z0-9-]+\.)+[A-Za-z]{2,}$")

app = Flask(__name__, template_folder=str(BASE_DIR), static_folder=None)

# Set a private environment variable before deployment.
app.secret_key = os.environ.get(
    "FACTORYIQ_SECRET_KEY",
    "dev-only-change-this-secret-before-deployment"
)

app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax"
)


# ---------------- DATABASE ----------------

def get_db():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    with closing(get_db()) as db:
        with db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    email TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)


def add_no_cache_headers(response):
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response


initialize_database()


# ---------------- PAGE ROUTES ----------------

@app.route("/")
def login_page():
    if session.get("user_id"):
        return add_no_cache_headers(redirect(url_for("dashboard")))

    return add_no_cache_headers(app.make_response(render_template("login.html")))


@app.route("/dashboard")
def dashboard():
    if not session.get("user_id"):
        return add_no_cache_headers(redirect(url_for("login_page")))

    return add_no_cache_headers(app.make_response(render_template("index.html")))


# Serve the existing CSS and JavaScript files.
@app.route("/<filename>")
def frontend_assets(filename):
    allowed_files = {
        "login.css",
        "login.js",
        "style.css",
        "script.js"
    }

    if filename not in allowed_files:
        return "Not found", 404

    return send_from_directory(BASE_DIR, filename)


# ---------------- REGISTRATION ----------------

@app.route("/api/register", methods=["POST"])
def register():
    raw_data = request.get_json(silent=True)
    data = raw_data if isinstance(raw_data, dict) else {}

    name = str(data.get("name", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))

    if not name or not email or not password:
        return jsonify({"message": "Please fill in all fields."}), 400

    if not EMAIL_PATTERN.match(email):
        return jsonify({"message": "Please enter a valid email address."}), 400

    if len(password) < 8:
        return jsonify({
            "message": "Password must contain at least 8 characters."
        }), 400

    password_hash = generate_password_hash(password)

    try:
        with closing(get_db()) as db:
            with db:
                db.execute(
                    """
                    INSERT INTO users (name, email, password_hash)
                    VALUES (?, ?, ?)
                    """,
                    (name, email, password_hash)
                )

        return jsonify({
            "message": "Account created successfully. Please sign in."
        }), 201

    except sqlite3.IntegrityError:
        return jsonify({
            "message": "This email is already registered."
        }), 409


# ---------------- LOGIN ----------------

@app.route("/api/login", methods=["POST"])
def login():
    raw_data = request.get_json(silent=True)
    data = raw_data if isinstance(raw_data, dict) else {}

    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))

    if not email or not password:
        return jsonify({
            "message": "Please enter both email and password."
        }), 400

    with closing(get_db()) as db:
        user = db.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        ).fetchone()

    if user is None or not check_password_hash(
        user["password_hash"], password
    ):
        return jsonify({
            "message": "Invalid email or password."
        }), 401

    session.clear()
    session["user_id"] = user["id"]
    session["user_name"] = user["name"]
    session["user_email"] = user["email"]

    return jsonify({
        "message": "Login successful.",
        "name": user["name"],
        "email": user["email"],
        "redirect": url_for("dashboard")
    })


# ---------------- CURRENT USER ----------------

@app.route("/api/me")
def current_user():
    if not session.get("user_id"):
        return add_no_cache_headers(jsonify({"loggedIn": False})), 401

    return add_no_cache_headers(jsonify({
        "loggedIn": True,
        "name": session.get("user_name"),
        "email": session.get("user_email")
    }))


# ---------------- LOGOUT ----------------

@app.route("/api/logout", methods=["POST"])
def logout():
    session.clear()

    return add_no_cache_headers(jsonify({
        "message": "Logged out successfully.",
        "redirect": url_for("login_page")
    }))


# ---------------- START APPLICATION ----------------

if __name__ == "__main__":
    initialize_database()
    print(app.url_map)
    print("FactoryIQ server is starting...")
    print("Open http://127.0.0.1:5000")

    app.run(host="127.0.0.1", port=5000, debug=True)