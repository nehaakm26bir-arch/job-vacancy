"""Entry point. Run with:  python app.py   then open http://127.0.0.1:5000"""
import os
from flask import Flask
import utils
from db import close_db, init_db


def create_app():
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-only-change-me"),
        DATABASE=os.path.join(app.instance_path, "portal.db"),
        UPLOAD_FOLDER=os.path.join(app.instance_path, "resumes"),
        MAX_CONTENT_LENGTH=2 * 1024 * 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
    )
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    app.teardown_appcontext(close_db)
    utils.init_app(app)

    import auth, jobs, seeker, employer, admin
    for module in (auth, jobs, seeker, employer, admin):
        app.register_blueprint(module.bp)

    with app.app_context():
        init_db()
    return app


if __name__ == "__main__":
    create_app().run(debug=True)
