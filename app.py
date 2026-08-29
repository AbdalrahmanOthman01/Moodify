"""
Moodify AI — Main Application Entry Point & Flask Factory.
Combines PyTorch Emotion Detection, Spotify Web API Integration,
SQLAlchemy SQLite Persistence, and Modern Dark Glassmorphism Frontend.
"""
import os
import logging
from flask import Flask, jsonify
from flask_cors import CORS
from config import Config
from database.db import init_db
from routes.auth_routes import auth_bp
from routes.emotion_routes import emotion_bp
from routes.spotify_routes import spotify_bp
from routes.recommendation_routes import recommendation_bp
from routes.view_routes import view_bp

# Configure logging format
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] %(levelname)s in %(module)s: %(message)s"
)
logger = logging.getLogger(__name__)


def create_app(config_class=Config):
    """Flask Application Factory."""
    app = Flask(
        __name__,
        template_folder=str(config_class.BASE_DIR / "templates"),
        static_folder=str(config_class.BASE_DIR / "static"),
    )
    app.config.from_object(config_class)

    # Enable CORS for local API testing
    CORS(app)

    # Ensure instance directory exists for SQLite database
    instance_dir = os.path.join(app.root_path, "instance")
    os.makedirs(instance_dir, exist_ok=True)

    # Initialize Database
    init_db(app)

    # Register Blueprints
    app.register_blueprint(view_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(emotion_bp)
    app.register_blueprint(spotify_bp)
    app.register_blueprint(recommendation_bp)

    # Custom Error Handlers
    @app.errorhandler(404)
    def page_not_found(e):
        return jsonify({
            "success": False,
            "data": None,
            "error": {"code": "NOT_FOUND", "message": "The requested API route or page was not found."}
        }), 404

    @app.errorhandler(500)
    def internal_server_error(e):
        logger.error(f"Internal Server Error: {e}", exc_info=True)
        return jsonify({
            "success": False,
            "data": None,
            "error": {"code": "INTERNAL_SERVER_ERROR", "message": "An unexpected server error occurred."}
        }), 500

    logger.info("Moodify AI Flask Application Initialized Successfully.")
    return app


app = create_app()

if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    app.run(host="127.0.0.1", port=port, debug=True)
