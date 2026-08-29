"""
SQLAlchemy Models for Moodify AI.
Defines User, SpotifyToken, UserTasteProfile, and RecommendationSession models.
"""
from datetime import datetime
import json
from database.db import db


class User(db.Model):
    """User account model."""
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    spotify_id = db.Column(db.String(128), unique=True, nullable=False, index=True)
    display_name = db.Column(db.String(128), nullable=True)
    email = db.Column(db.String(128), nullable=True)
    profile_image = db.Column(db.String(512), nullable=True)
    country = db.Column(db.String(10), nullable=True)
    product = db.Column(db.String(32), nullable=True)  # premium / free
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    tokens = db.relationship("SpotifyToken", backref="user", uselist=False, cascade="all, delete-orphan")
    taste_profile = db.relationship("UserTasteProfile", backref="user", uselist=False, cascade="all, delete-orphan")
    recommendation_sessions = db.relationship("RecommendationSession", backref="user", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "spotify_id": self.spotify_id,
            "display_name": self.display_name or self.spotify_id,
            "email": self.email,
            "profile_image": self.profile_image,
            "country": self.country,
            "product": self.product,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class SpotifyToken(db.Model):
    """Spotify OAuth token storage."""
    __tablename__ = "spotify_tokens"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, unique=True)
    access_token = db.Column(db.Text, nullable=False)
    refresh_token = db.Column(db.Text, nullable=False)
    expires_at = db.Column(db.DateTime, nullable=False)
    scope = db.Column(db.Text, nullable=True)

    def is_expired(self):
        return datetime.utcnow() >= self.expires_at


class UserTasteProfile(db.Model):
    """User Spotify music taste vector and top preferences."""
    __tablename__ = "user_taste_profiles"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, unique=True)
    top_artists_json = db.Column(db.Text, nullable=True, default="[]")
    top_tracks_json = db.Column(db.Text, nullable=True, default="[]")
    top_genres_json = db.Column(db.Text, nullable=True, default="{}")
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    @property
    def top_artists(self):
        try:
            return json.loads(self.top_artists_json or "[]")
        except Exception:
            return []

    @top_artists.setter
    def top_artists(self, value):
        self.top_artists_json = json.dumps(value or [])

    @property
    def top_tracks(self):
        try:
            return json.loads(self.top_tracks_json or "[]")
        except Exception:
            return []

    @top_tracks.setter
    def top_tracks(self, value):
        self.top_tracks_json = json.dumps(value or [])

    @property
    def top_genres(self):
        try:
            return json.loads(self.top_genres_json or "{}")
        except Exception:
            return {}

    @top_genres.setter
    def top_genres(self, value):
        self.top_genres_json = json.dumps(value or {})

    def to_dict(self):
        return {
            "top_artists": self.top_artists,
            "top_tracks": self.top_tracks,
            "top_genres": self.top_genres,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class RecommendationSession(db.Model):
    """Record of emotion detection and music recommendation sessions."""
    __tablename__ = "recommendation_sessions"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    detected_emotion = db.Column(db.String(32), nullable=False)
    emotion_confidence = db.Column(db.Float, nullable=False)
    all_probabilities_json = db.Column(db.Text, nullable=True, default="{}")
    recommendations_json = db.Column(db.Text, nullable=False, default="[]")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    @property
    def all_probabilities(self):
        try:
            return json.loads(self.all_probabilities_json or "{}")
        except Exception:
            return {}

    @all_probabilities.setter
    def all_probabilities(self, value):
        self.all_probabilities_json = json.dumps(value or {})

    @property
    def recommendations(self):
        try:
            return json.loads(self.recommendations_json or "[]")
        except Exception:
            return []

    @recommendations.setter
    def recommendations(self, value):
        self.recommendations_json = json.dumps(value or [])

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "detected_emotion": self.detected_emotion,
            "emotion_confidence": self.emotion_confidence,
            "all_probabilities": self.all_probabilities,
            "recommendations": self.recommendations,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
