"""
Database initialization and SQLAlchemy instance management.
"""
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def init_db(app):
    """
    Initialize SQLAlchemy database with Flask application.
    Creates all tables automatically if they do not exist.
    """
    db.init_app(app)
    with app.app_context():
        db.create_all()
