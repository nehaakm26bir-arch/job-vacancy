"""Shared helpers: current user loading, CSRF protection, role guards, constants."""
import functools
import secrets
from flask import abort, flash, g, redirect, render_template, request, session, url_for
from db import get_db

JOB_TYPES = ["Full-time", "Part-time", "Contract", "Internship", "Freelance"]
CATEGORIES = ["IT & Software", "Finance & Accounting", "Marketing", "Sales", "Customer Service",
              "Education", "Healthcare", "Engineering", "Design", "Human Resources", "Other"]
STATUSES = ["Pending", "Reviewed", "Shortlisted", "Rejected", "Hired"]


def csrf_token():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    return session["csrf"]


def login_required(*roles):
    """Require a logged-in user, optionally restricted to the given roles."""
    def decorator(view):
        @functools.wraps(view)
        def wrapped(*args, **kwargs):
            if g.user is None:
                flash("Please log in to continue.", "error")
                return redirect(url_for("auth.login", next=request.path))
            if roles and g.user["role"] not in roles:
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return decorator


def home_for(user):
    return url_for({"seeker": "seeker.dashboard", "employer": "employer.dashboard",
                    "admin": "admin.dashboard"}[user["role"]])


def init_app(app):
    @app.before_request
    def load_user():
        g.user = None
        if session.get("uid"):
            g.user = get_db().execute(
                "SELECT * FROM users WHERE id=? AND active=1", (session["uid"],)).fetchone()
            if g.user is None:
                session.clear()

    @app.before_request
    def check_csrf():
        if request.method == "POST":
            sent, expected = request.form.get("csrf_token", ""), session.get("csrf", "")
            if not expected or not secrets.compare_digest(sent, expected):
                abort(400)

    app.jinja_env.globals.update(csrf_token=csrf_token, JOB_TYPES=JOB_TYPES,
                                 CATEGORIES=CATEGORIES, STATUSES=STATUSES)

    @app.errorhandler(400)
    @app.errorhandler(403)
    @app.errorhandler(404)
    @app.errorhandler(413)
    def error(e):
        msgs = {400: "The request could not be verified. Go back and try again.",
                403: "You don't have permission to view this page.",
                404: "We couldn't find that page.",
                413: "That file is too large. The limit is 2 MB."}
        return render_template("error.html", code=e.code, message=msgs.get(e.code, "Something went wrong.")), e.code
