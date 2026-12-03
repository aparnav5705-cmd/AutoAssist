import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

class Config:
    """Base configuration settings."""
    SECRET_KEY = os.environ.get("SECRET_KEY", "autoassist-dev-super-secret-key-2026")
    INSTANCE_DIR = BASE_DIR / "instance"
    DATABASE = str(INSTANCE_DIR / "autoassist.db")
    SQLALCHEMY_DATABASE_URI = f"sqlite:///{INSTANCE_DIR / 'autoassist.db'}"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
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
    SQLALCHEMY_DATABASE_URI = f"sqlite:///{BASE_DIR / 'instance' / 'test_autoassist.db'}"

class ProductionConfig(Config):
    """Production environment configuration."""
    DEBUG = False
    SECRET_KEY = os.environ.get("SECRET_KEY", "change-this-in-production")

config = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
    "default": DevelopmentConfig
}
