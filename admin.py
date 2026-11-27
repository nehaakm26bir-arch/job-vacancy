"""Admin module: platform overview, user management, job moderation."""
from flask import Blueprint, abort, flash, g, redirect, render_template, url_for
from db import get_db
from utils import login_required

bp = Blueprint("admin", __name__, url_prefix="/admin")


@bp.route("/")
@login_required("admin")
def dashboard():
    db = get_db()
    count = lambda sql: db.execute(sql).fetchone()[0]
    stats = {"Job seekers": count("SELECT COUNT(*) FROM users WHERE role='seeker'"),
             "Employers": count("SELECT COUNT(*) FROM users WHERE role='employer'"),
             "Jobs posted": count("SELECT COUNT(*) FROM jobs"),
             "Applications": count("SELECT COUNT(*) FROM applications")}
    users = db.execute("SELECT * FROM users WHERE role!='admin' ORDER BY created_at DESC, id DESC").fetchall()
    jobs = db.execute("SELECT * FROM jobs ORDER BY created_at DESC, id DESC").fetchall()
    return render_template("admin.html", stats=stats, users=users, jobs=jobs)


@bp.route("/users/<int:user_id>/toggle", methods=["POST"])
@login_required("admin")
def toggle_user(user_id):
    db = get_db()
    u = db.execute("SELECT * FROM users WHERE id=? AND role!='admin'", (user_id,)).fetchone()
    if u is None:
        abort(404)
    db.execute("UPDATE users SET active=? WHERE id=?", (0 if u["active"] else 1, user_id))
    db.commit()
    flash("User disabled." if u["active"] else "User enabled.", "success")
    return redirect(url_for("admin.dashboard"))


@bp.route("/jobs/<int:job_id>/delete", methods=["POST"])
@login_required("admin")
def delete_job(job_id):
    db = get_db()
    db.execute("DELETE FROM jobs WHERE id=?", (job_id,))
    db.commit()
    flash("Job removed.", "success")
    return redirect(url_for("admin.dashboard"))
