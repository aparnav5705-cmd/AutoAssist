import os
import secrets
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

BASE_DIR = Path(__file__).resolve().parent


def _resolve_db_path() -> Path:
    """Resolve SQLite database path from environment or default instance folder."""
    custom_db = os.environ.get("DATABASE_PATH")
    if custom_db and custom_db.strip():
        p = Path(custom_db.strip())
        return p if p.is_absolute() else (BASE_DIR / p).resolve()

    data_dir = os.environ.get("DATA_DIR")
    if data_dir and data_dir.strip():
        d = Path(data_dir.strip())
        d = d if d.is_absolute() else (BASE_DIR / d).resolve()
        return d / "autoassist.db"

    return BASE_DIR / "instance" / "autoassist.db"


_DEFAULT_DB_PATH = _resolve_db_path()


class Config:
    """Base configuration settings."""
    SECRET_KEY = os.environ.get("SECRET_KEY", "autoassist-dev-super-secret-key-2026")
    INSTANCE_DIR = BASE_DIR / "instance"
    DATABASE = str(_DEFAULT_DB_PATH)
    SQLALCHEMY_DATABASE_URI = (
        os.environ.get("SQLALCHEMY_DATABASE_URI")
        or os.environ.get("DATABASE_URL")
        or f"sqlite:///{_DEFAULT_DB_PATH.as_posix()}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"connect_args": {"timeout": 30}}

    # Bootstrap options for fresh SQLite deployments
    AUTO_SEED_DB = os.environ.get("AUTO_SEED_DB", "false").lower() in ("true", "1", "yes")

    # Cookie & Security Defaults
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

    # SMTP Email Configuration (Loaded safely from Environment Variables)
    MAIL_SERVER = os.environ.get("MAIL_SERVER")
    MAIL_PORT = int(os.environ.get("MAIL_PORT", 587))
    MAIL_USE_TLS = os.environ.get("MAIL_USE_TLS", "true").lower() in ("true", "1", "yes")
    MAIL_USERNAME = os.environ.get("MAIL_USERNAME")
    MAIL_PASSWORD = os.environ.get("MAIL_PASSWORD")
    MAIL_DEFAULT_SENDER = os.environ.get("MAIL_DEFAULT_SENDER", "no-reply@autoassist.com")
    RESET_TOKEN_EXPIRATION_MINUTES = int(os.environ.get("RESET_TOKEN_EXPIRATION_MINUTES", 60))


class DevelopmentConfig(Config):
    """Development environment configuration."""
    DEBUG = True
    TEMPLATES_AUTO_RELOAD = True
    SEND_FILE_MAX_AGE_DEFAULT = 0


class TestingConfig(Config):
    """Testing environment configuration."""
    TESTING = True
    DATABASE = str(BASE_DIR / "instance" / "test_autoassist.db")
    SQLALCHEMY_DATABASE_URI = f"sqlite:///{(BASE_DIR / 'instance' / 'test_autoassist.db').as_posix()}"
    AUTO_SEED_DB = False
    SESSION_COOKIE_SECURE = False


class ProductionConfig(Config):
    """Production environment configuration for Render + Gunicorn."""
    DEBUG = False
    TESTING = False
    _env_secret = os.environ.get("SECRET_KEY")
    SECRET_KEY = _env_secret if (_env_secret and _env_secret.strip()) else secrets.token_hex(32)
    SECRET_KEY_CONFIGURED = bool(_env_secret and _env_secret.strip())

    SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "true").lower() in ("true", "1", "yes")
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    PREFERRED_URL_SCHEME = "https"

    # Seed empty initial database on first boot unless explicitly disabled
    AUTO_SEED_DB = os.environ.get("AUTO_SEED_DB", "true").lower() in ("true", "1", "yes")


config = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
    "default": DevelopmentConfig,
}
