"""
View Routes Blueprint.
Renders main HTML templates for frontend user interface.
"""
from flask import Blueprint, render_template, session
from database.models import User, UserTasteProfile, RecommendationSession

view_bp = Blueprint("views", __name__)


def get_session_context():
    user_id = session.get("user_id")
    user = User.query.get(user_id) if user_id else None
    demo_mode = session.get("demo_mode", False) or (user is None)
    return {
        "user": user,
        "authenticated": user is not None,
        "demo_mode": demo_mode,
    }


@view_bp.route("/")
def index():
    """Landing Page"""
    ctx = get_session_context()
    return render_template("index.html", **ctx)


@view_bp.route("/dashboard")
def dashboard():
    """Main Dashboard Page"""
    ctx = get_session_context()

    # Retrieve latest recommendation session if available
    latest_session = None
    if ctx["user"]:
        latest_session = RecommendationSession.query.filter_by(user_id=ctx["user"].id)\
            .order_by(RecommendationSession.created_at.desc()).first()

    ctx["latest_session"] = latest_session
    return render_template("dashboard.html", **ctx)


@view_bp.route("/mood")
def mood():
    """Facial Mood Detection Studio"""
    ctx = get_session_context()
    return render_template("mood.html", **ctx)


@view_bp.route("/recommendations")
def recommendations():
    """Full Recommendations Feed Page"""
    ctx = get_session_context()
    return render_template("recommendations.html", **ctx)


@view_bp.route("/profile")
def profile():
    """User Taste & Spotify Analytics Profile"""
    ctx = get_session_context()

    taste_profile = None
    if ctx["user"]:
        taste_profile = UserTasteProfile.query.filter_by(user_id=ctx["user"].id).first()

    ctx["taste_profile"] = taste_profile
    return render_template("profile.html", **ctx)


@view_bp.route("/settings")
def settings():
    """Application & Recommendation Settings"""
    ctx = get_session_context()
    return render_template("settings.html", **ctx)
