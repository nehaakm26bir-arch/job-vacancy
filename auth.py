"""Authentication module: register, login, logout."""
import sqlite3
from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash
from db import get_db
from utils import home_for

bp = Blueprint("auth", __name__)


@bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        f = request.form
        name, email = f.get("name", "").strip(), f.get("email", "").strip().lower()
        role, company = f.get("role", "seeker"), f.get("company", "").strip()
        password = f.get("password", "")
        error = None
        if not name or not email:
            error = "Name and email are required."
        elif role not in ("seeker", "employer"):
            error = "Choose a valid account type."
        elif role == "employer" and not company:
            error = "Company name is required for employer accounts."
        elif len(password) < 8:
            error = "Password must be at least 8 characters."
        elif password != f.get("confirm", ""):
            error = "Passwords do not match."
        if not error:
            try:
                db = get_db()
                db.execute("INSERT INTO users (name,email,password_hash,role,company) VALUES (?,?,?,?,?)",
                           (name, email, generate_password_hash(password), role, company))
                db.commit()
                flash("Account created. You can log in now.", "success")
                return redirect(url_for("auth.login"))
            except sqlite3.IntegrityError:
                error = "An account with that email already exists."
        flash(error, "error")
    return render_template("register.html")


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        user = get_db().execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        if user and check_password_hash(user["password_hash"], request.form.get("password", "")):
            if not user["active"]:
                flash("This account has been disabled.", "error")
            else:
                session.clear()
                session["uid"] = user["id"]
                nxt = request.args.get("next", "")
                return redirect(nxt if nxt.startswith("/") and not nxt.startswith("//") else home_for(user))
        else:
            flash("Incorrect email or password.", "error")
    return render_template("login.html")


@bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("jobs.index"))
