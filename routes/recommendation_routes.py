"""
Recommendation Routes API Blueprint.
Handles generating mood-aware music recommendations and retrieving past session logs.
"""
import logging
from flask import Blueprint, request, session, jsonify
from database.db import db
from database.models import User, UserTasteProfile, RecommendationSession
from services.spotify_service import SpotifyService, get_demo_fallback_tracks
from services.recommendation_service import RecommendationEngine
from core.emotion_mapping import get_emotion_metadata

logger = logging.getLogger(__name__)

recommendation_bp = Blueprint("recommendation", __name__)


def get_current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    return User.query.get(user_id)


@recommendation_bp.route("/api/recommendations/generate", methods=["POST"])
def api_generate_recommendations():
    """
    POST /api/recommendations/generate
    Body JSON:
    {
        "emotion": "happy",
        "confidence": 0.91,
        "all_probabilities": {...},
        "custom_weights": {"artist": 0.35, "mood": 0.35, ...}  (optional)
    }
    """
    try:
        data = request.get_json(silent=True) or {}
        emotion = (data.get("emotion") or "happy").lower().strip()
        confidence = float(data.get("confidence", 0.85))
        all_probs = data.get("all_probabilities", {})
        custom_weights = data.get("custom_weights")

        user = get_current_user()
        meta = get_emotion_metadata(emotion)
        keywords = meta.get("search_keywords", ["pop"])

        favorite_artists = []
        if user:
            taste = UserTasteProfile.query.filter_by(user_id=user.id).first()
            if taste:
                favorite_artists = taste.top_artists

        if not favorite_artists:
            # Default favorite artists for guest preview
            favorite_artists = [
                {"name": "The Weeknd"},
                {"name": "Drake"},
                {"name": "Travis Scott"},
                {"name": "Arctic Monkeys"},
                {"name": "Lana Del Rey"}
            ]

        # 1. Fetch Candidate Tracks via Spotify Service
        spotify_service = SpotifyService(user) if user else SpotifyService()
        candidate_tracks = spotify_service.fetch_candidate_tracks_for_recommendation(
            favorite_artists=favorite_artists,
            target_keywords=keywords,
            limit=40
        )

        # 2. Run Recommendation Engine Scoring & Ranking
        engine = RecommendationEngine(weights=custom_weights)
        ranked_recommendations = engine.rank_tracks(
            candidate_tracks=candidate_tracks,
            emotion_name=emotion,
            confidence=confidence,
            user=user
        )

        # Top 15 recommendations
        final_recs = ranked_recommendations[:15]

        # 3. Store Session Record in Database
        try:
            sess_record = RecommendationSession(
                user_id=user.id if user else None,
                detected_emotion=emotion,
                emotion_confidence=confidence,
                all_probabilities=all_probs,
                recommendations=final_recs
            )
            db.session.add(sess_record)
            db.session.commit()
            session_id = sess_record.id
        except Exception as db_err:
            logger.warning(f"Could not save recommendation session to DB: {db_err}")
            session_id = None

        return jsonify({
            "success": True,
            "data": {
                "session_id": session_id,
                "detected_emotion": emotion,
                "emotion_confidence": confidence,
                "meta": meta,
                "recommendations": final_recs,
                "total_candidates_evaluated": len(candidate_tracks)
            },
            "error": None
        }), 200

    except Exception as e:
        logger.error(f"Generate recommendations failed: {e}", exc_info=True)
        return jsonify({
            "success": False,
            "data": None,
            "error": {
                "code": "RECOMMENDATION_FAILED",
                "message": f"Could not generate recommendations: {str(e)}"
            }
        }), 500


@recommendation_bp.route("/api/recommendations/history")
def api_recommendation_history():
    """GET /api/recommendations/history"""
    user = get_current_user()
    if not user:
        return jsonify({"success": True, "data": {"history": []}, "error": None})

    sessions = RecommendationSession.query.filter_by(user_id=user.id)\
        .order_by(RecommendationSession.created_at.desc()).limit(10).all()

    return jsonify({
        "success": True,
        "data": {
            "history": [s.to_dict() for s in sessions]
        },
        "error": None
    })
