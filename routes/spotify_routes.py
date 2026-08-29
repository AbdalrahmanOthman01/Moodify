"""
Spotify Data API Routes.
Exposes authenticated user profile, top artists, top tracks, and genre analytics.
"""
from flask import Blueprint, session, jsonify
from database.models import User, UserTasteProfile
from services.spotify_service import SpotifyService, get_demo_fallback_tracks

spotify_bp = Blueprint("spotify", __name__)


def get_current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    return User.query.get(user_id)


@spotify_bp.route("/api/spotify/profile")
def api_spotify_profile():
    """GET /api/spotify/profile"""
    user = get_current_user()
    if not user:
        return jsonify({
            "success": True,
            "data": {
                "authenticated": False,
                "display_name": "Guest User",
                "spotify_id": "guest",
                "profile_image": None
            },
            "error": None
        })

    return jsonify({
        "success": True,
        "data": {
            "authenticated": True,
            "user": user.to_dict()
        },
        "error": None
    })


@spotify_bp.route("/api/spotify/top-artists")
def api_top_artists():
    """GET /api/spotify/top-artists"""
    user = get_current_user()
    if not user:
        # Fallback default artists for guest preview mode
        demo_artists = [
            {"id": "art_1", "name": "The Weeknd", "genres": ["pop", "r&b"], "image": "https://i.scdn.co/image/ab6761610000e5eb214c3ccd014f40545932d365"},
            {"id": "art_2", "name": "Drake", "genres": ["hip hop", "rap"], "image": "https://i.scdn.co/image/ab6761610000e5eb4293385d324db855814dabb7"},
            {"id": "art_3", "name": "Travis Scott", "genres": ["rap", "hip hop"], "image": "https://i.scdn.co/image/ab6761610000e5eb19086a04bf37b8d7593c6606"},
            {"id": "art_4", "name": "Arctic Monkeys", "genres": ["garage rock", "indie rock"], "image": "https://i.scdn.co/image/ab6761610000e5eb7da39dea0cbd7274026364bf"},
            {"id": "art_5", "name": "Lana Del Rey", "genres": ["art pop", "pop"], "image": "https://i.scdn.co/image/ab6761610000e5eb8716b17789a744ca57a07d6f"},
        ]
        return jsonify({"success": True, "data": {"top_artists": demo_artists}, "error": None})

    taste = UserTasteProfile.query.filter_by(user_id=user.id).first()
    if not taste or not taste.top_artists:
        service = SpotifyService(user)
        taste = service.update_user_taste_profile()

    top_artists = taste.top_artists if taste else []
    return jsonify({
        "success": True,
        "data": {"top_artists": top_artists},
        "error": None
    })


@spotify_bp.route("/api/spotify/top-tracks")
def api_top_tracks():
    """GET /api/spotify/top-tracks"""
    user = get_current_user()
    if not user:
        return jsonify({"success": True, "data": {"top_tracks": get_demo_fallback_tracks()}, "error": None})

    taste = UserTasteProfile.query.filter_by(user_id=user.id).first()
    if not taste or not taste.top_tracks:
        service = SpotifyService(user)
        taste = service.update_user_taste_profile()

    top_tracks = taste.top_tracks if taste else []
    return jsonify({
        "success": True,
        "data": {"top_tracks": top_tracks},
        "error": None
    })
