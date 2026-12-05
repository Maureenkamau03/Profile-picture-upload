
import os

basedir = os.path.abspath(os.path.dirname(__file__))


class Config(object):
    '''All application configurations.

    Configure your environment variables in the .env file at the project root.
    If a value is missing there, sensible defaults are used for local
    development (for example, SQLite instead of Postgres).
    '''

    # Web form security
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'you-cannot-guess'

    # Database configurations
    # Prefer DATABASE_URL from the environment; fall back to a local SQLite file.
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'sqlite:///' + os.path.join(basedir, 'app.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # --- Profile photo uploads ---
    # Flask itself rejects any request bigger than this (2 MB) with a 413 error
    MAX_CONTENT_LENGTH = 2 * 1024 * 1024
    # Where uploaded photos are saved on disk
    PROFILE_PICS_FOLDER = os.path.join(basedir, 'app', 'static', 'img', 'profile_pics')
    # File types we accept
    ALLOWED_IMAGE_EXTENSIONS = ['jpg', 'jpeg', 'png', 'gif']
    # Photos are shrunk to fit inside this box (width, height) in pixels
    PROFILE_PIC_SIZE = (300, 300)

    # Email
    MAIL_SERVER = os.environ.get('MAIL_SERVER')
    MAIL_PORT = int(os.environ.get('MAIL_PORT') or 25)
    MAIL_USE_TLS = os.environ.get('MAIL_USE_TLS') is not None
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME')
    MAIL_PASSWORD = os.environ.get('SENDGRID_API_KEY')
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_DEFAULT_SENDER')
    ADMINS = os.environ.get('ADMINS', '').split(',') if os.environ.get('ADMINS') else []
    TECH_ADMIN = os.environ.get('TECH_ADMIN')

    # Deployment / logging
    LOG_TO_STDOUT = os.environ.get('LOG_TO_STDOUT')
    UPLOAD_FOLDER = os.environ.get('UPLOAD_FOLDER')

    # reCAPTCHA configuration
    RECAPTCHA_PUBLIC_KEY = os.environ.get('RECAPTCHA_PUBLIC_KEY')
    RECAPTCHA_PRIVATE_KEY = os.environ.get('RECAPTCHA_PRIVATE_KEY')

