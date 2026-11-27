"""Database module: SQLite connection, schema creation and demo seed data."""
import os
import sqlite3
from flask import current_app, g
from werkzeug.security import generate_password_hash


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(_=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    with open(os.path.join(os.path.dirname(__file__), "schema.sql")) as f:
        db.executescript(f.read())
    if db.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        seed(db)
    db.commit()


def seed(db):
    """Demo data so the portal is not empty on first run."""
    def user(name, email, pw, role, company=""):
        return db.execute(
            "INSERT INTO users (name,email,password_hash,role,company) VALUES (?,?,?,?,?)",
            (name, email, generate_password_hash(pw), role, company)).lastrowid

    user("Administrator", "admin@jobportal.local", "Admin@123", "admin")
    emp = user("Meera Nair", "employer@demo.com", "Employer@123", "employer", "Kaveri Tech Solutions")
    user("Arun Kumar", "seeker@demo.com", "Seeker@123", "seeker")
    jobs = [
        ("Junior Web Developer", "Erode, Tamil Nadu", "Full-time", "IT & Software", "₹3.0 – 4.5 LPA",
         "Build and maintain responsive websites for our clients using HTML, CSS, JavaScript and Python.",
         "Basic knowledge of HTML/CSS/JS\nGood communication\nBachelor's degree in CS or related field"),
        ("Accounts Executive", "Coimbatore, Tamil Nadu", "Full-time", "Finance & Accounting", "₹2.4 – 3.2 LPA",
         "Handle day-to-day bookkeeping, GST filing and vendor reconciliations.",
         "B.Com or M.Com\nTally and Excel proficiency\n1+ year of experience"),
        ("Digital Marketing Intern", "Remote", "Internship", "Marketing", "₹10,000 / month",
         "Support social media campaigns, content calendars and basic SEO tasks.",
         "Currently studying or recently graduated\nCreative writing skills"),
        ("Customer Support Associate", "Chennai, Tamil Nadu", "Part-time", "Customer Service", "₹15,000 / month",
         "Respond to customer queries by phone and email and resolve issues promptly.",
         "Fluency in Tamil and English\nPatient and well-organised"),
    ]
    for title, loc, typ, cat, sal, desc, req in jobs:
        db.execute(
            "INSERT INTO jobs (employer_id,title,company,location,type,category,salary,description,requirements)"
            " VALUES (?,?,?,?,?,?,?,?,?)",
            (emp, title, "Kaveri Tech Solutions", loc, typ, cat, sal, desc, req))
