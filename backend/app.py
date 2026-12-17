import sqlite3
from flask import Flask, jsonify, request
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash

from database import get_db_connection, init_db

app = Flask(__name__)
CORS(app)

# Ensure tables exist whenever the Flask server starts
init_db()


@app.route("/api/health")
def health_check():
    return jsonify({
        "status": "ok",
        "message": "Expense Splitter backend is running!"
    })


@app.route("/api/signup", methods=["POST"])
def signup():
    data = request.get_json() or {}

    name = data.get("name", "").strip()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not name or not email or not password:
        return jsonify({"error": "Name, email, and password are required"}), 400

    password_hash = generate_password_hash(password)

    conn = get_db_connection()
    try:
        cursor = conn.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            (name, email, password_hash)
        )
        conn.commit()
        user_id = cursor.lastrowid
    except sqlite3.IntegrityError:
        return jsonify({"error": "An account with this email already exists"}), 409
    finally:
        conn.close()

    return jsonify({
        "message": "User created successfully",
        "user": {
            "id": user_id,
            "name": name,
            "email": email
        }
    }), 201

@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json() or {}

    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not email or not password:
        return jsonify({"error": "Email and password are required"}), 400

    conn = get_db_connection()
    try:
        user = conn.execute(
            "SELECT id, name, email, password_hash FROM users WHERE email = ?",
            (email,)
        ).fetchone()
    finally:
        conn.close()

    if user is None or not check_password_hash(user["password_hash"], password):
        return jsonify({"error": "Invalid email or password"}), 401

    return jsonify({
        "message": "Login successful",
        "user": {
            "id": user["id"],
            "name": user["name"],
            "email": user["email"]
        }
    }), 200



@app.route("/api/groups", methods=["POST"])
def create_group():
    data = request.get_json() or {}

    name = data.get("name", "").strip()
    created_by = data.get("created_by")

    if not name or not created_by:
        return jsonify({"error": "Group name and created_by user ID are required"}), 400

    conn = get_db_connection()
    try:
        # 1. Create the group
        cursor = conn.execute(
            "INSERT INTO groups (name, created_by) VALUES (?, ?)",
            (name, created_by)
        )
        group_id = cursor.lastrowid

        # 2. Automatically add the creator as the first member of the group
        conn.execute(
            "INSERT INTO group_members (group_id, user_id) VALUES (?, ?)",
            (group_id, created_by)
        )
        conn.commit()
    except sqlite3.IntegrityError:
        return jsonify({"error": "Invalid user ID"}), 400
    finally:
        conn.close()

    return jsonify({
        "message": "Group created successfully",
        "group": {
            "id": group_id,
            "name": name,
            "created_by": created_by
        }
    }), 201


@app.route("/api/groups", methods=["GET"])
def get_groups():
    user_id = request.args.get("user_id")

    if not user_id:
        return jsonify({"error": "user_id query parameter is required"}), 400

    conn = get_db_connection()
    try:
        rows = conn.execute(
            """
            SELECT g.id, g.name, g.created_by, g.created_at
            FROM groups g
            JOIN group_members gm ON g.id = gm.group_id
            WHERE gm.user_id = ?
            ORDER BY g.created_at DESC
            """,
            (user_id,)
        ).fetchall()
    finally:
        conn.close()

    groups = [dict(row) for row in rows]
    return jsonify({"groups": groups}), 200

if __name__ == "__main__":
    app.run(debug=True, port=5000)