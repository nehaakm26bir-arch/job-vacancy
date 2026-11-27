"""Public jobs module: home page, search/filter listing, job details, applying."""
import os
import uuid
from datetime import date
from flask import Blueprint, current_app, flash, g, redirect, render_template, request, url_for, abort
from werkzeug.utils import secure_filename
from db import get_db
from utils import login_required

bp = Blueprint("jobs", __name__)
PER_PAGE = 8
ALLOWED = {".pdf", ".doc", ".docx"}
OPEN = "j.active=1 AND (j.deadline='' OR j.deadline>=?)"


@bp.route("/")
def index():
    db = get_db()
    today = date.today().isoformat()
    latest = db.execute(f"SELECT j.* FROM jobs j WHERE {OPEN} ORDER BY j.created_at DESC, j.id DESC LIMIT 6", (today,)).fetchall()
    stats = {
        "jobs": db.execute(f"SELECT COUNT(*) FROM jobs j WHERE {OPEN}", (today,)).fetchone()[0],
        "companies": db.execute("SELECT COUNT(DISTINCT company) FROM jobs j WHERE " + OPEN, (today,)).fetchone()[0],
        "seekers": db.execute("SELECT COUNT(*) FROM users WHERE role='seeker'").fetchone()[0],
    }
    return render_template("index.html", latest=latest, stats=stats)


@bp.route("/jobs")
def listing():
    q, loc = request.args.get("q", "").strip(), request.args.get("location", "").strip()
    jtype, cat = request.args.get("type", ""), request.args.get("category", "")
    where, args = [OPEN], [date.today().isoformat()]
    if q:
        where.append("(j.title LIKE ? OR j.company LIKE ? OR j.description LIKE ?)")
        args += [f"%{q}%"] * 3
    if loc:
        where.append("j.location LIKE ?")
        args.append(f"%{loc}%")
    if jtype:
        where.append("j.type=?")
        args.append(jtype)
    if cat:
        where.append("j.category=?")
        args.append(cat)
    clause, db = " AND ".join(where), get_db()
    total = db.execute(f"SELECT COUNT(*) FROM jobs j WHERE {clause}", args).fetchone()[0]
    page = max(request.args.get("page", 1, type=int), 1)
    rows = db.execute(f"SELECT j.* FROM jobs j WHERE {clause} ORDER BY j.created_at DESC, j.id DESC LIMIT ? OFFSET ?",
                      args + [PER_PAGE, (page - 1) * PER_PAGE]).fetchall()
    base = {k: v for k, v in request.args.items() if k != "page" and v}
    pages = max((total + PER_PAGE - 1) // PER_PAGE, 1)
    return render_template("jobs.html", jobs=rows, total=total, page=page, pages=pages, base=base,
                           f={"q": q, "location": loc, "type": jtype, "category": cat})


@bp.route("/jobs/<int:job_id>")
def detail(job_id):
    db = get_db()
    job = db.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
    if job is None or (not job["active"] and not (g.user and (g.user["id"] == job["employer_id"] or g.user["role"] == "admin"))):
        abort(404)
    applied = None
    if g.user and g.user["role"] == "seeker":
        applied = db.execute("SELECT * FROM applications WHERE job_id=? AND seeker_id=?", (job_id, g.user["id"])).fetchone()
    expired = bool(job["deadline"]) and job["deadline"] < date.today().isoformat()
    return render_template("job_detail.html", job=job, applied=applied, expired=expired)


@bp.route("/jobs/<int:job_id>/apply", methods=["POST"])
@login_required("seeker")
def apply(job_id):
    db = get_db()
    job = db.execute(f"SELECT j.* FROM jobs j WHERE j.id=? AND {OPEN}", (job_id, date.today().isoformat())).fetchone()
    if job is None:
        abort(404)
    file = request.files.get("resume")
    ext = os.path.splitext(file.filename or "")[1].lower() if file else ""
    if not file or ext not in ALLOWED:
        flash("Upload your resume as a PDF, DOC or DOCX file.", "error")
        return redirect(url_for("jobs.detail", job_id=job_id))
    if db.execute("SELECT 1 FROM applications WHERE job_id=? AND seeker_id=?", (job_id, g.user["id"])).fetchone():
        flash("You have already applied for this job.", "error")
        return redirect(url_for("jobs.detail", job_id=job_id))
    stored = f"{uuid.uuid4().hex}{ext}"
    file.save(os.path.join(current_app.config["UPLOAD_FOLDER"], secure_filename(stored)))
    db.execute("INSERT INTO applications (job_id,seeker_id,cover_note,resume) VALUES (?,?,?,?)",
               (job_id, g.user["id"], request.form.get("cover_note", "").strip()[:2000], stored))
    db.commit()
    flash("Application submitted. Track its status from your dashboard.", "success")
    return redirect(url_for("seeker.dashboard"))
