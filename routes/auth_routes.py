"""
Spotify OAuth Authentication Routes.
Handles Spotify login redirect, OAuth callback token exchange, session creation, and logout.
"""
import logging
from flask import Blueprint, request, redirect, session, jsonify, url_for
from config import Config
from database.models import User
from services.spotify_service import create_spotify_oauth, SpotifyService

logger = logging.getLogger(__name__)

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login")
def login():
    """Redirects user to Spotify OAuth login consent screen."""
    if not Config.SPOTIFY_CLIENT_ID or not Config.SPOTIFY_CLIENT_SECRET:
        logger.warning("Spotify Client ID / Secret missing in configuration.")
        session["demo_mode"] = True
        return redirect(url_for("views.dashboard", demo=1))

    # Dynamically determine redirect URI matching current browser host or Config default
    current_host = request.host_url.rstrip('/')
    dynamic_redirect_uri = f"{current_host}/api/spotify/callback"

    try:
        oauth = create_spotify_oauth(redirect_uri=dynamic_redirect_uri)
        auth_url = oauth.get_authorize_url()
        return redirect(auth_url)
    except Exception as err:
        logger.warning(f"Could not generate Spotify authorization URL: {err}. Falling back to automatic guest session.")
        session["demo_mode"] = True
        return redirect(url_for("views.dashboard", demo=1))


@auth_bp.route("/callback")
@auth_bp.route("/api/spotify/callback")
def callback():
    """Handles Spotify OAuth redirect callback code."""
    error = request.args.get("error")
    if error:
        logger.warning(f"Spotify OAuth Error: {error}. Automatically enabling guest mode session.")
        session["demo_mode"] = True
        return redirect(url_for("views.dashboard", auth_notice="demo_mode"))

    code = request.args.get("code")
    if not code:
        session["demo_mode"] = True
        return redirect(url_for("views.dashboard", auth_notice="demo_mode"))

    current_host = request.host_url.rstrip('/')
    dynamic_redirect_uri = f"{current_host}/api/spotify/callback"

    try:
        try:
            user, token_record = SpotifyService.process_oauth_callback(code, redirect_uri=dynamic_redirect_uri)
        except Exception:
            # Fallback to default Config redirect URI if dynamic URI token exchange fails
            user, token_record = SpotifyService.process_oauth_callback(code, redirect_uri=Config.SPOTIFY_REDIRECT_URI)

        session["user_id"] = user.id
        session["spotify_id"] = user.spotify_id
        session.pop("demo_mode", None)
        logger.info(f"User '{user.spotify_id}' authenticated successfully.")
        return redirect(url_for("views.dashboard"))
    except Exception as e:
        logger.error(f"Spotify callback exception: {e}. Enabling automatic guest taste session.")
        session["demo_mode"] = True
        return redirect(url_for("views.dashboard", auth_notice="demo_mode"))


@auth_bp.route("/logout")
def logout():
    """Clears user session."""
    session.clear()
    return redirect(url_for("views.index"))


@auth_bp.route("/api/auth/status")
def auth_status():
    """Returns current user authentication status as JSON."""
    user_id = session.get("user_id")
    if not user_id:
        return jsonify({
            "success": True,
            "authenticated": False,
            "demo_mode": session.get("demo_mode", False),
            "user": None
        })

    user = User.query.get(user_id)
    if not user:
        session.clear()
        return jsonify({
            "success": True,
            "authenticated": False,
            "user": None
        })

    return jsonify({
        "success": True,
        "authenticated": True,
        "demo_mode": False,
        "user": user.to_dict()
    })
