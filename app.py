import sqlite3
import os
import hmac
import datetime
import re

import jwt
from flask import (
    Flask, request, redirect, url_for, render_template,
    make_response, g, flash
)
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", os.urandom(24).hex())
csrf = CSRFProtect(app)

JWT_SECRET = app.secret_key
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_MINUTES = 60

DATABASE = "carbon_credits.db"


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(exception):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    if not os.path.exists(DATABASE):
        db = sqlite3.connect(DATABASE)
        with open("schema.sql", "r") as f:
            db.executescript(f.read())
        db.commit()
        db.close()


def create_jwt(email):
    payload = {
        "sub": email,
        "exp": datetime.datetime.now(datetime.timezone.utc)
        + datetime.timedelta(minutes=JWT_EXPIRATION_MINUTES),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def get_logged_in_user():
    token = request.cookies.get("token")
    if not token:
        return None
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload.get("sub")
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None


def validate_email(email):
    if not email or not isinstance(email, str):
        return False
    return bool(re.match(r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$", email))


def validate_positive_integer(value):
    try:
        num = int(value)
        if num <= 0:
            return None
        return num
    except (ValueError, TypeError):
        return None


@app.route("/")
def index():
    user = get_logged_in_user()
    if user:
        return redirect(url_for("dashboard"))
    return render_template("login.html")


@app.route("/login", methods=["POST"])
def login():
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    db = get_db()

    user = db.execute(
        "SELECT email, name, password FROM users WHERE email = ?", (email,)
    ).fetchone()

    dummy_hash = generate_password_hash("dummy_password")

    if user is None:
        check_password_hash(dummy_hash, password)
        flash("Invalid credentials.", "error")
        return render_template("login.html"), 401

    if not check_password_hash(user["password"], password):
        flash("Invalid credentials.", "error")
        return render_template("login.html"), 401

    token = create_jwt(user["email"])
    response = make_response(redirect(url_for("dashboard")))

    response.set_cookie(
        "token", token, httponly=True, samesite="Strict", max_age=3600
    )
    return response


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        return render_template("register.html")

    email = request.form.get("email", "").strip().lower()
    name = request.form.get("name", "").strip()
    password = request.form.get("password", "")

    if not validate_email(email):
        flash("Please enter a valid email address.", "error")
        return render_template("register.html"), 400

    if not name or len(name) > 100:
        flash("Please enter a valid name (1-100 characters).", "error")
        return render_template("register.html"), 400

    if len(password) < 8:
        flash("Password must be at least 8 characters.", "error")
        return render_template("register.html"), 400

    db = get_db()

    existing = db.execute(
        "SELECT email FROM users WHERE email = ?", (email,)
    ).fetchone()

    if existing:
        flash("Registration could not be completed. Please try again or log in.", "error")
        return render_template("register.html"), 400

    hashed_password = generate_password_hash(password)

    db.execute(
        "INSERT INTO users (email, name, password) VALUES (?, ?, ?)",
        (email, name, hashed_password),
    )
    db.execute(
        "INSERT INTO accounts (owner, balance) VALUES (?, ?)",
        (email, 500),
    )
    db.commit()

    flash("Account created! Please log in.", "success")
    return redirect(url_for("index"))


@app.route("/dashboard")
def dashboard():
    user_email = get_logged_in_user()
    if not user_email:
        return redirect(url_for("index"))

    db = get_db()

    user = db.execute(
        "SELECT email, name FROM users WHERE email = ?", (user_email,)
    ).fetchone()

    if not user:
        return redirect(url_for("logout"))

    accounts = db.execute(
        "SELECT id, balance FROM accounts WHERE owner = ?", (user_email,)
    ).fetchall()

    return render_template("dashboard.html", user=user, accounts=accounts)


@app.route("/details/<int:account_id>")
def details(account_id):
    user_email = get_logged_in_user()
    if not user_email:
        return redirect(url_for("index"))

    db = get_db()

    account = db.execute(
        "SELECT id, owner, balance FROM accounts WHERE id = ?", (account_id,)
    ).fetchone()

    if not account:
        flash("Account not found.", "error")
        return redirect(url_for("dashboard"))

    if account["owner"] != user_email:
        flash("Access denied.", "error")
        return redirect(url_for("dashboard"))

    return render_template("details.html", account=account)


@app.route("/transfer", methods=["GET"])
def transfer_form():
    user_email = get_logged_in_user()
    if not user_email:
        return redirect(url_for("index"))

    db = get_db()
    accounts = db.execute(
        "SELECT id, balance FROM accounts WHERE owner = ?", (user_email,)
    ).fetchall()

    return render_template("transfer.html", accounts=accounts)


@app.route("/transfer", methods=["POST"])
def transfer():
    user_email = get_logged_in_user()
    if not user_email:
        return redirect(url_for("index"))

    db = get_db()

    accounts = db.execute(
        "SELECT id, balance FROM accounts WHERE owner = ?", (user_email,)
    ).fetchall()

    from_account_id = validate_positive_integer(request.form.get("from_account"))
    to_account_id = validate_positive_integer(request.form.get("to_account"))
    amount = validate_positive_integer(request.form.get("amount"))

    if not from_account_id or not to_account_id or not amount:
        flash("Invalid input. Please provide valid account IDs and a positive amount.", "error")
        return render_template("transfer.html", accounts=accounts), 400

    if from_account_id == to_account_id:
        flash("Cannot transfer to the same account.", "error")
        return render_template("transfer.html", accounts=accounts), 400

    if amount > 1000:
        flash("Maximum transfer amount is 1,000 carbon credits per transaction.", "error")
        return render_template("transfer.html", accounts=accounts), 400

    from_account = db.execute(
        "SELECT id, owner, balance FROM accounts WHERE id = ? AND owner = ?",
        (from_account_id, user_email),
    ).fetchone()

    if not from_account:
        flash("Source account not found or access denied.", "error")
        return render_template("transfer.html", accounts=accounts), 403

    to_account = db.execute(
        "SELECT id FROM accounts WHERE id = ?", (to_account_id,)
    ).fetchone()

    if not to_account:
        flash("Destination account not found.", "error")
        return render_template("transfer.html", accounts=accounts), 400

    if from_account["balance"] < amount:
        flash("Insufficient carbon credits.", "error")
        return render_template("transfer.html", accounts=accounts), 400

    try:
        db.execute(
            "UPDATE accounts SET balance = balance - ? WHERE id = ?",
            (amount, from_account_id),
        )
        db.execute(
            "UPDATE accounts SET balance = balance + ? WHERE id = ?",
            (amount, to_account_id),
        )
        db.commit()
    except sqlite3.IntegrityError:
        db.rollback()
        flash("Transfer failed due to a constraint violation.", "error")
        return render_template("transfer.html", accounts=accounts), 400

    flash(f"Successfully transferred {amount} carbon credits!", "success")
    return redirect(url_for("dashboard"))


@app.route("/logout")
def logout():
    response = make_response(redirect(url_for("index")))
    response.set_cookie("token", "", max_age=0)
    flash("You have been logged out.", "success")
    return response


@app.errorhandler(400)
def bad_request(e):
    flash("Bad request. Your form submission could not be processed.", "error")
    return redirect(url_for("index"))


@app.errorhandler(404)
def not_found(e):
    return render_template("login.html"), 404


if __name__ == "__main__":
    init_db()
    app.run(debug=True, port=3002)
