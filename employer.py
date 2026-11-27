"""Employer module: post/edit/close/delete jobs, review applicants, download resumes."""
from flask import Blueprint, abort, current_app, flash, g, redirect, render_template, request, send_from_directory, url_for
from db import get_db
from utils import CATEGORIES, JOB_TYPES, STATUSES, login_required

bp = Blueprint("employer", __name__)
FIELDS = ("title", "company", "location", "type", "category", "salary", "description", "requirements", "deadline")


def own_job(job_id):
    job = get_db().execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
    if job is None:
        abort(404)
    if job["employer_id"] != g.user["id"]:
        abort(403)
    return job


@bp.route("/employer")
@login_required("employer")
def dashboard():
    jobs = get_db().execute(
        "SELECT j.*, (SELECT COUNT(*) FROM applications a WHERE a.job_id=j.id) AS applicants "
        "FROM jobs j WHERE j.employer_id=? ORDER BY j.created_at DESC, j.id DESC", (g.user["id"],)).fetchall()
    return render_template("employer_dashboard.html", jobs=jobs)


def read_form():
    data = {k: request.form.get(k, "").strip() for k in FIELDS}
    if not all([data["title"], data["company"], data["location"], data["description"]]):
        return data, "Title, company, location and description are required."
    if data["type"] not in JOB_TYPES or data["category"] not in CATEGORIES:
        return data, "Choose a valid job type and category."
    return data, None


@bp.route("/employer/jobs/new", methods=["GET", "POST"])
@login_required("employer")
def new_job():
    data = {"company": g.user["company"]}
    if request.method == "POST":
        data, error = read_form()
        if error:
            flash(error, "error")
        else:
            db = get_db()
            db.execute("INSERT INTO jobs (employer_id,title,company,location,type,category,salary,description,requirements,deadline)"
                       " VALUES (?,?,?,?,?,?,?,?,?,?)", (g.user["id"], *[data[k] for k in FIELDS]))
            db.commit()
            flash("Job posted.", "success")
            return redirect(url_for("employer.dashboard"))
    return render_template("job_form.html", job=data, editing=False)


@bp.route("/employer/jobs/<int:job_id>/edit", methods=["GET", "POST"])
@login_required("employer")
def edit_job(job_id):
    job = own_job(job_id)
    if request.method == "POST":
        data, error = read_form()
        if error:
            flash(error, "error")
            job = data
        else:
            db = get_db()
            db.execute("UPDATE jobs SET title=?,company=?,location=?,type=?,category=?,salary=?,description=?,requirements=?,deadline=? WHERE id=?",
                       (*[data[k] for k in FIELDS], job_id))
            db.commit()
            flash("Job updated.", "success")
            return redirect(url_for("employer.dashboard"))
    return render_template("job_form.html", job=job, editing=True)


@bp.route("/employer/jobs/<int:job_id>/toggle", methods=["POST"])
@login_required("employer")
def toggle_job(job_id):
    job = own_job(job_id)
    db = get_db()
    db.execute("UPDATE jobs SET active=? WHERE id=?", (0 if job["active"] else 1, job_id))
    db.commit()
    flash("Job closed." if job["active"] else "Job reopened.", "success")
    return redirect(url_for("employer.dashboard"))


@bp.route("/employer/jobs/<int:job_id>/delete", methods=["POST"])
@login_required("employer")
def delete_job(job_id):
    own_job(job_id)
    db = get_db()
    db.execute("DELETE FROM jobs WHERE id=?", (job_id,))
    db.commit()
    flash("Job deleted.", "success")
    return redirect(url_for("employer.dashboard"))


@bp.route("/employer/jobs/<int:job_id>/applicants")
@login_required("employer")
def applicants(job_id):
    job = own_job(job_id)
    rows = get_db().execute(
        "SELECT a.*, u.name, u.email FROM applications a JOIN users u ON u.id=a.seeker_id "
        "WHERE a.job_id=? ORDER BY a.created_at DESC", (job_id,)).fetchall()
    return render_template("applicants.html", job=job, apps=rows)


@bp.route("/employer/applications/<int:app_id>/status", methods=["POST"])
@login_required("employer")
def set_status(app_id):
    db = get_db()
    a = db.execute("SELECT a.*, j.employer_id FROM applications a JOIN jobs j ON j.id=a.job_id WHERE a.id=?", (app_id,)).fetchone()
    if a is None:
        abort(404)
    if a["employer_id"] != g.user["id"]:
        abort(403)
    status = request.form.get("status")
    if status in STATUSES:
        db.execute("UPDATE applications SET status=? WHERE id=?", (status, app_id))
        db.commit()
        flash("Status updated.", "success")
    return redirect(url_for("employer.applicants", job_id=a["job_id"]))


@bp.route("/resume/<int:app_id>")
@login_required()
def resume(app_id):
    a = get_db().execute("SELECT a.*, j.employer_id FROM applications a JOIN jobs j ON j.id=a.job_id WHERE a.id=?", (app_id,)).fetchone()
    if a is None:
        abort(404)
    if g.user["role"] != "admin" and g.user["id"] not in (a["seeker_id"], a["employer_id"]):
        abort(403)
    return send_from_directory(current_app.config["UPLOAD_FOLDER"], a["resume"], as_attachment=True)
