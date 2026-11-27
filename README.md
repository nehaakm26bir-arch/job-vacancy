# HireLink – Job Vacancy Portal

A simple, responsive job portal built with **Python (Flask) + SQLite**. No external database needed.

## Run it
```bash
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5000. The database and demo data are created automatically on first run.

## Demo accounts
| Role | Email | Password |
|---|---|---|
| Admin | admin@jobportal.local | Admin@123 |
| Employer | employer@demo.com | Employer@123 |
| Job seeker | seeker@demo.com | Seeker@123 |

## Modules
| File | Purpose |
|---|---|
| `app.py` | App factory, config, blueprint registration |
| `db.py` / `schema.sql` | SQLite connection, tables, demo seed data |
| `utils.py` | Login/role guards, CSRF protection, error pages, constants |
| `auth.py` | Register, login, logout |
| `jobs.py` | Home, search + filters + pagination, job details, apply with resume upload |
| `seeker.py` | Seeker dashboard (application tracking) |
| `employer.py` | Post/edit/close/delete jobs, view applicants, update status, resume download |
| `admin.py` | Stats, disable/enable users, remove jobs |
| `templates/`, `static/css/` | Pages and stylesheet |

## Before going live
Set a strong `SECRET_KEY` environment variable, change the demo passwords, run behind a production server
(e.g. `gunicorn "app:create_app()"`) and use HTTPS. Resumes are stored in `instance/resumes/`.
