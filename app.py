import os
from pathlib import Path
from flask import Flask, render_template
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

def create_app(config_name=None):
    """Application factory for AutoAssist."""
    if config_name is None:
        config_name = os.environ.get("FLASK_ENV", "development")

    app = Flask(__name__, instance_relative_config=True)

    if isinstance(config_name, str):
        config_obj = config.get(config_name, config["default"])
    elif config_name is not None:
        config_obj = config_name
    else:
        config_obj = config["default"]

    app.config.from_object(config_obj)

    # Ensure the instance directory exists
    try:
        os.makedirs(app.instance_path, exist_ok=True)
    except OSError:
        pass

    # Initialize SQLAlchemy ORM
    db.init_app(app)

    # Register database context teardown
    app.teardown_appcontext(close_db)

    # Register blueprints (Modular MVC: 4 Roles + Main + Auth)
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

    # Automatically create and initialize database if it doesn't exist
    db_file = Path(app.config["DATABASE"])
    if not db_file.exists():
        with app.app_context():
            init_db(app.config["DATABASE"])

    return app

app = create_app()

# AutoAssist application entrypoint
if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
