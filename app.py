import logging
import os
from pathlib import Path
from flask import Flask, render_template
from werkzeug.middleware.proxy_fix import ProxyFix
import click

from config import config
from extensions import db
from database import close_db, init_db
from controllers.main import main_bp
from controllers.auth import auth_bp
from controllers.customer import customer_bp
from controllers.workshop import workshop_bp
from controllers.mechanic import mechanic_bp
from controllers.admin import admin_bp

logger = logging.getLogger(__name__)


def _bootstrap_database(app):
    """Ensure SQLite schema exists and optionally seed an empty database safely."""
    db_path = Path(app.config["DATABASE"])
    db_path.parent.mkdir(parents=True, exist_ok=True)

    with app.app_context():
        if not db_path.exists():
            init_db(str(db_path))
        else:
            from database import get_db
            conn = get_db(str(db_path))
            has_users = conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='users'"
            ).fetchone()
            if not has_users:
                init_db(str(db_path))

        if app.config.get("AUTO_SEED_DB"):
            try:
                from database import get_db
                conn = get_db(str(db_path))
                user_count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
                if user_count == 0:
                    from seed import seed_database
                    seed_database(str(db_path), force=False)
                    logger.info("Initialized empty database with default AutoAssist data.")
            except Exception as exc:
                logger.warning(f"Database auto-seed skipped: {exc}")


def create_app(config_name=None):
    """Application factory for AutoAssist."""
    if config_name is None:
        default_env = "production" if os.environ.get("RENDER") else "development"
        config_name = os.environ.get("APP_ENV") or os.environ.get("FLASK_ENV") or default_env

    app = Flask(__name__, instance_relative_config=True)

    if isinstance(config_name, str):
        config_obj = config.get(config_name, config["default"])
    elif config_name is not None:
        config_obj = config_name
    else:
        config_obj = config["default"]

    app.config.from_object(config_obj)

    if not app.debug and not app.testing and not app.config.get("SECRET_KEY_CONFIGURED", True):
        logger.warning(
            "SECRET_KEY environment variable is not set; using an ephemeral per-process key. "
            "Configure SECRET_KEY in production to keep sessions persistent across restarts."
        )

    # Trust reverse-proxy headers (HTTPS / Host) on platforms such as Render
    if not app.testing and app.config.get("PREFERRED_URL_SCHEME") == "https":
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)

    # Ensure the instance and database parent directories exist
    for dir_path in (app.instance_path, str(Path(app.config["DATABASE"]).parent)):
        try:
            os.makedirs(dir_path, exist_ok=True)
        except OSError:
            pass

    # Initialize SQLAlchemy ORM
    db.init_app(app)

    # Register database context teardown
    app.teardown_appcontext(close_db)

    # Register blueprints (Modular MVC: Customer, Workshop, Mechanic, Admin, Main, Auth)
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(customer_bp)
    app.register_blueprint(workshop_bp)
    app.register_blueprint(mechanic_bp)
    app.register_blueprint(admin_bp)

    # Register custom error handlers
    @app.errorhandler(400)
    def bad_request(error):
        return render_template("errors/400.html"), 400

    @app.errorhandler(403)
    def forbidden(error):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def page_not_found(error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def internal_server_error(error):
        return render_template("errors/500.html"), 500

    # Context processor for customer live unread notifications count and vehicle catalog
    @app.context_processor
    def inject_notifications():
        from flask import session
        from utils.vehicle_catalog import get_catalog_payload
        ctx = {"unread_notifications_count": 0, "vehicle_catalog": get_catalog_payload()}
        if "user_id" in session:
            try:
                from services.feedback_service import get_unread_notification_count
                ctx["unread_notifications_count"] = get_unread_notification_count(session["user_id"])
            except Exception:
                pass
        return ctx

    # CLI commands for database lifecycle
    @app.cli.command("init-db")
    def init_db_command():
        """Initialize the database schema."""
        init_db(app.config["DATABASE"])
        click.echo("AutoAssist database initialized successfully with foreign keys enabled.")

    @app.cli.command("seed-db")
    def seed_db_command():
        """Seed the database with development test fixtures."""
        from seed import seed_database
        seed_database(app.config["DATABASE"])
        click.echo("AutoAssist development database seeded successfully.")

    # Automatically create and initialize database if it doesn't exist or has no tables
    if not app.testing:
        _bootstrap_database(app)

    return app


app = create_app()

# AutoAssist application entrypoint
if __name__ == "__main__":
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", 5000))
    app.run(host=host, port=port, debug=app.config.get("DEBUG", False))
