"""Job seeker module: dashboard listing the seeker's applications."""
from flask import Blueprint, g, render_template
from db import get_db
from utils import login_required

bp = Blueprint("seeker", __name__, url_prefix="/seeker")


@bp.route("/dashboard")
@login_required("seeker")
def dashboard():
    apps = get_db().execute(
        "SELECT a.*, j.title, j.company, j.location FROM applications a "
        "JOIN jobs j ON j.id=a.job_id WHERE a.seeker_id=? ORDER BY a.created_at DESC", (g.user["id"],)).fetchall()
    return render_template("seeker_dashboard.html", apps=apps)
