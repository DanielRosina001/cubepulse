from flask import Flask, render_template, request, redirect, session, jsonify
from flask_session import Session
from werkzeug.security import check_password_hash, generate_password_hash
from cs50 import SQL
from functools import wraps
from scramble import generate_scramble
from statistics import calculate_best_ao5, calculate_best_ao12, calculate_session_statistics
import os
import sqlite3

# Initialization
app = Flask(__name__)

app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
Session(app)

if not os.path.exists('cube_timer.db'):
    conn = sqlite3.connect('cube_timer.db')
    cursor = conn.cursor()

    with open('schema.sql', 'r') as f:
        schema = f.read()
        cursor.executescript(schema)

    conn.commit()
    conn.close()

db = SQL("sqlite:///cube_timer.db")

# To reset database: DELETE FROM users;, DELETE FROM sessions;, DELETE FROM solves;


def login_required(f):
    """Decorator routes to require login."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        user_id = session.get("user_id")

        if user_id is None:
            return redirect("/login")
        
        result = db.execute("SELECT id FROM users WHERE id = ?", user_id)
        if not result: 
            session.clear()
            return redirect("/login")
        return f(*args, **kwargs)
    return decorated_function


@app.route("/")
@login_required
def index():
    """Main timer page"""

    # Get current session
    current_session = db.execute(
        "SELECT * FROM sessions WHERE user_id = ? ORDER BY created_at DESC LIMIT 1",
        session["user_id"]
    )

    if not current_session:
        # Create new session
        db.execute(
            "INSERT INTO sessions (user_id, name) VALUES (?, ?)",
            session["user_id"], "Session 1"
        )
        current_session = db.execute(
            "SELECT * FROM sessions WHERE user_id = ? ORDER BY created_at DESC LIMIT 1",
            session["user_id"]
        )

    session["current_session_id"] = current_session[0]["id"]

    # Get recent solves
    recent_solves = db.execute(
        "SELECT * FROM solves WHERE session_id = ? ORDER BY created_at DESC LIMIT 10",
        session["current_session_id"]
    )

    # Get all solves 
    all_solves = db.execute(
        "SELECT * FROM solves WHERE session_id = ? ORDER BY created_at ASC",
        session["current_session_id"]
    )

    # Calculate statistics
    if all_solves:
        times = [solve["time"] for solve in all_solves if not solve["dnf"]]
        if times:
            avg = sum(times) / len(times)
            best = min(times)
        else:
            avg = 0
            best = 0
        best_ao5 = calculate_best_ao5(all_solves)
        best_ao12 = calculate_best_ao12(all_solves)
    else:
        avg = None
        best = None
        best_ao5 = None
        best_ao12 = None

    return render_template("index.html",
                          solves=recent_solves,
                          avg=avg,
                          best=best,
                          best_ao5=best_ao5,
                          best_ao12=best_ao12,
                          num_solves=len(all_solves),
                          session_name=current_session[0]["name"])


@app.route("/scramble")
@login_required
def get_scramble():
    """Get new scramble"""
    new_scramble = generate_scramble()
    return jsonify({"scramble": new_scramble})


@app.route("/save_solve", methods=["POST"])
@login_required
def save_solve():
    """Save solve"""
    data = request.get_json()

    scramble_text = data.get("scramble")
    time = data.get("time")
    dnf = data.get("dnf", False)
    plus_two = data.get("plus_two", False)

    if not scramble_text or time is None:
        return jsonify({"error": "Missing required fields"}), 400

    # Adjust time if +2
    if plus_two:
        time += 2

    db.execute(
        "INSERT INTO solves (session_id, scramble, time, dnf, plus_two) VALUES (?, ?, ?, ?, ?)",
        session["current_session_id"], scramble_text, time, dnf, plus_two
    )

    return jsonify({"success": True})


@app.route("/delete_solve/<int:solve_id>", methods=["POST"])
@login_required
def delete_solve(solve_id):
    """Delete specific solve"""
    # Verification
    solve = db.execute(
        "SELECT s.* FROM solves s JOIN sessions sess ON s.session_id = sess.id WHERE s.id = ? AND sess.user_id = ?",
        solve_id, session["user_id"]
    )

    if not solve:
        return jsonify({"error": "Solve not found"}), 404

    db.execute("DELETE FROM solves WHERE id = ?", solve_id)
    return jsonify({"success": True})


@app.route("/history")
@login_required
def history():
    """View all sessions and solves"""
    sessions_list = db.execute(
        "SELECT * FROM sessions WHERE user_id = ? ORDER BY created_at DESC",
        session["user_id"]
    )

    # Get statistics for each session
    for sess in sessions_list:
        # Get solves
        all_solves = db.execute(
            "SELECT time, dnf FROM solves WHERE session_id = ? ORDER BY created_at ASC",
            sess["id"]
        )

        sess["solve_count"] = len(all_solves)

        # Calculate stats
        if all_solves:
            valid_times = [s["time"] for s in all_solves if not s["dnf"]]
            sess["best_time"] = min(valid_times) if valid_times else None
            sess["best_ao5"] = calculate_best_ao5(all_solves)
            sess["best_ao12"] = calculate_best_ao12(all_solves)
        else:
            sess["best_time"] = None
            sess["best_ao5"] = None
            sess["best_ao12"] = None

    return render_template("history.html", sessions=sessions_list)


@app.route("/session/<int:session_id>")
@login_required
def view_session(session_id):
    """View details of specific session"""
    # Verification
    sess = db.execute(
        "SELECT * FROM sessions WHERE id = ? AND user_id = ?",
        session_id, session["user_id"]
    )

    if not sess:
        return redirect("/history")

    solves = db.execute(
        "SELECT * FROM solves WHERE session_id = ? ORDER BY created_at DESC",
        session_id
    )

    # Calculate stats
    stats = calculate_session_statistics(solves)

    return render_template("session.html", session=sess[0], solves=solves, stats=stats)


@app.route("/new_session", methods=["POST"])
@login_required
def new_session():
    """Create new session"""
    name = request.form.get("name", "New Session")

    db.execute(
        "INSERT INTO sessions (user_id, name) VALUES (?, ?)",
        session["user_id"], name
    )

    return redirect("/")


@app.route("/rename_session/<int:session_id>", methods=["POST"])
@login_required
def rename_session(session_id):
    """Rename session"""
    # Get new name
    data = request.get_json()
    new_name = data.get("name")

    if not new_name or not new_name.strip():
        return jsonify({"error": "Session name cannot be empty"}), 400

    # Verification
    sess = db.execute(
        "SELECT * FROM sessions WHERE id = ? AND user_id = ?",
        session_id, session["user_id"]
    )

    if not sess:
        return jsonify({"error": "Session not found"}), 404

    # Update session name
    db.execute(
        "UPDATE sessions SET name = ? WHERE id = ?",
        new_name.strip(), session_id
    )

    return jsonify({"success": True, "name": new_name.strip()})


@app.route("/delete_session/<int:session_id>", methods=["POST"])
@login_required
def delete_session(session_id):
    """Delete session and all its solves"""
    # Verification
    sess = db.execute(
        "SELECT * FROM sessions WHERE id = ? AND user_id = ?",
        session_id, session["user_id"]
    )

    if not sess:
        return jsonify({"error": "Session not found"}), 404

    # Delete session
    db.execute("DELETE FROM sessions WHERE id = ?", session_id)

    return jsonify({"success": True})


@app.route("/login", methods=["GET", "POST"])
def login():
    """Log user in"""
    session.clear()

    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        if not username or not password:
            return render_template("login.html", error="Must provide username and password")

        rows = db.execute("SELECT * FROM users WHERE username = ?", username)

        if len(rows) != 1 or not check_password_hash(rows[0]["hash"], password):
            return render_template("login.html", error="Invalid username and/or password")

        session["user_id"] = rows[0]["id"]
        session["username"] = rows[0]["username"]

        return redirect("/")

    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    """Register user"""
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        confirmation = request.form.get("confirmation")

        if not username or not password or not confirmation:
            return render_template("register.html", error="All fields are required")

        if password != confirmation:
            return render_template("register.html", error="Passwords do not match")

        # Check if username exists
        existing = db.execute("SELECT * FROM users WHERE username = ?", username)
        if existing:
            return render_template("register.html", error="Username already exists")

        # Insert new user
        hash_pw = generate_password_hash(password)
        db.execute("INSERT INTO users (username, hash) VALUES (?, ?)", username, hash_pw)

        # Log user in
        user = db.execute("SELECT * FROM users WHERE username = ?", username)
        session["user_id"] = user[0]["id"]
        session["username"] = user[0]["username"]

        return redirect("/")

    return render_template("register.html")


@app.route("/logout")
def logout():
    """Log user out"""
    session.clear()
    return redirect("/login")


if __name__ == "__main__":
    app.run()
