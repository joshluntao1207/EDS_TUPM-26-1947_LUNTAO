import os
from pathlib import Path
from urllib.parse import urlparse

from flask import (Flask, abort, flash, redirect, render_template, request,
                   send_from_directory, url_for)
from flask_login import LoginManager, current_user, login_required, login_user, logout_user
from flask_wtf.csrf import CSRFError, CSRFProtect

from analysis import pipeline
from forms import LoginForm, RegisterForm
from models import User, db

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "outputs"


def create_app():
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass
    app = Flask(__name__)
    key = os.environ.get("FLASK_SECRET_KEY")
    if not key:
        raise RuntimeError("FLASK_SECRET_KEY is not set. See README.md (Setup).")
    app.config.update(SECRET_KEY=key, SQLALCHEMY_DATABASE_URI="sqlite:///users.db",
                      SQLALCHEMY_TRACK_MODIFICATIONS=False,
                      SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")
    db.init_app(app)
    CSRFProtect(app)
    login_manager = LoginManager(app)
    login_manager.login_view = "login"
    login_manager.login_message = "Please sign in to open the research dashboard."
    login_manager.login_message_category = "info"

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    with app.app_context():
        db.create_all()

    def safe_next(target):
        return target if target and not urlparse(target).netloc and target.startswith("/") else None

    @app.route("/")
    def home():
        return render_template("home.html", topic_id=pipeline.TOPIC_ID, title=pipeline.TITLE)

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if current_user.is_authenticated:
            return redirect(url_for("dashboard"))
        form = RegisterForm()
        if form.validate_on_submit():
            user = User(email=form.email.data.strip().lower())
            user.set_password(form.password.data)
            db.session.add(user)
            db.session.commit()
            flash("Account created. Sign in to open the dashboard.", "success")
            return redirect(url_for("login"))
        return render_template("register.html", form=form)

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if current_user.is_authenticated:
            return redirect(url_for("dashboard"))
        form = LoginForm()
        if form.validate_on_submit():
            user = User.query.filter_by(email=form.email.data.strip().lower()).first()
            if user and user.check_password(form.password.data):
                login_user(user)
                return redirect(safe_next(request.args.get("next")) or url_for("dashboard"))
            flash("Incorrect email or password.", "error")
        return render_template("login.html", form=form)

    @app.route("/logout", methods=["POST"])
    @login_required
    def logout():
        logout_user()
        return redirect(url_for("signed_out"))

    @app.route("/signed-out")
    def signed_out():
        return render_template("signed_out.html")

    @app.route("/dashboard")
    @login_required
    def dashboard():
        return render_template("dashboard.html", s=pipeline.latest_summary(),
                               topic_id=pipeline.TOPIC_ID, title=pipeline.TITLE)

    @app.route("/analysis/run", methods=["POST"])
    @login_required
    def run_analysis():
        try:
            s = pipeline.run_analysis()
            flash(f"Analysis finished in {s['runtime_s']} s: {s['clean']['final_rows']} rows analyzed.", "success")
        except pipeline.PipelineError as exc:
            flash(f"Analysis could not run: {exc}", "error")
        return redirect(url_for("dashboard"))

    @app.route("/outputs/<path:filename>")
    @login_required
    def output_file(filename):
        return send_from_directory(OUTPUT_DIR, filename)  # blocks path traversal

    @app.route("/methodology")
    def methodology():
        return render_template("methodology.html", topic_id=pipeline.TOPIC_ID, title=pipeline.TITLE)

    @app.errorhandler(CSRFError)
    def csrf_error(err):
        flash("Your form expired. Please try again.", "error")
        return redirect(request.referrer or url_for("login"))

    @app.errorhandler(404)
    def not_found(err):
        return render_template("error.html", code=404, message="That page does not exist."), 404

    @app.errorhandler(500)
    def server_error(err):
        return render_template("error.html", code=500, message="Something went wrong on our side."), 500

    return app


app = create_app() if os.environ.get("FLASK_SECRET_KEY") else None

if __name__ == "__main__":
    (app or create_app()).run(debug=False)
