"""
Config module for Moodify AI.
Loads settings from environment variables with sensible defaults.
"""
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Base directory of the project (handles PyInstaller sys._MEIPASS frozen executable path)
if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
    BASE_DIR = Path(sys._MEIPASS)
else:
    BASE_DIR = Path(__file__).resolve().parent

# Load environment variables from .env file if present
load_dotenv(BASE_DIR / ".env")


class Config:
    """Application configuration settings."""
    BASE_DIR = BASE_DIR
    SECRET_KEY = os.getenv("SECRET_KEY", "dev_secret_key_moodify_2026")

    # SQLAlchemy Database
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL", f"sqlite:///{BASE_DIR / 'instance' / 'moodify.db'}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Spotify API Credentials
    SPOTIFY_CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID", "").strip()
    SPOTIFY_CLIENT_SECRET = os.getenv("SPOTIFY_CLIENT_SECRET", "").strip()
    SPOTIFY_REDIRECT_URI = os.getenv(
        "SPOTIFY_REDIRECT_URI", "http://127.0.0.1:5000/api/spotify/callback"
    ).strip()
    SPOTIFY_SCOPE = (
        "user-read-private "
        "user-read-email "
        "user-top-read "
        "user-read-recently-played "
        "playlist-read-private"
    )

    # Emotion AI PyTorch Model Configuration
    MODEL_PATH = BASE_DIR / os.getenv("MODEL_PATH", "models/best_emotion_cnn.pth")
    IMAGE_SIZE = 48
    IMAGE_CHANNELS = 1
    DATASET_MEAN = 0.504854
    DATASET_STD = 0.255173
    EMOTION_CLASSES = [
        "angry",
        "fear",
        "happy",
        "neutral",
        "sad",
        "surprise",
    ]

    # Recommendation Engine Weights (Defaults)
    DEFAULT_WEIGHTS = {
        "mood": 0.35,
        "artist": 0.35,
        "genre": 0.15,
        "history": 0.10,
        "popularity": 0.05,
    }
