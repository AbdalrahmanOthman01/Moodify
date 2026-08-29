"""
Recommendation Engine Service.
Implements multi-factor recommendation scoring formula:
Score = w_mood * MoodScore + w_artist * ArtistScore + w_genre * GenreScore
        + w_history * HistoryScore + w_pop * PopularityScore - RepetitionPenalty
Generates ranked track lists with human-friendly rationale explanations.
"""
import logging
from config import Config
from core.emotion_mapping import get_emotion_metadata
from database.models import UserTasteProfile, RecommendationSession

logger = logging.getLogger(__name__)


class RecommendationEngine:
    """Configurable multi-factor recommendation scoring system."""

    def __init__(self, weights=None):
        self.weights = weights or Config.DEFAULT_WEIGHTS
        self.normalize_weights()

    def normalize_weights(self):
        """Ensures sum of active positive weights equals 1.0."""
        total = sum(self.weights.values())
        if total > 0:
            self.weights = {k: round(v / total, 4) for k, v in self.weights.items()}

    def compute_artist_affinity_score(self, candidate_track, top_artists):
        """
        Calculates artist preference score S_artist(t) in range [0.0, 1.0].
        Checks if any candidate track artist matches user's top artists.
        Rank-weighted: top 3 artists get highest score (1.0), top 10 get 0.75, top 20 get 0.50.
        """
        if candidate_track.get("source") == "favorite_artist" or candidate_track.get("matched_artist"):
            default_score = 1.0
        else:
            default_score = 0.50

        if not top_artists:
            return default_score

        candidate_artists = [a.lower().strip() for a in candidate_track.get("artists", [])]
        candidate_ids = candidate_track.get("artist_ids", [])

        best_score = 0.0
        for idx, fav in enumerate(top_artists):
            fav_id = fav.get("id") if isinstance(fav, dict) else None
            fav_name = fav.get("name", "").lower().strip() if isinstance(fav, dict) else str(fav).lower().strip()

            matched = False
            if fav_id and fav_id in candidate_ids:
                matched = True
            elif any(fav_name == ca or fav_name in ca for ca in candidate_artists):
                matched = True

            if matched:
                if idx < 3:
                    rank_score = 1.0
                elif idx < 10:
                    rank_score = 0.75
                else:
                    rank_score = 0.50
                best_score = max(best_score, rank_score)

        return max(best_score, default_score if default_score == 1.0 else 0.0)

    def compute_mood_compatibility_score(self, candidate_track, emotion_name, confidence):
        """
        Calculates mood compatibility score S_mood(t) in range [0.0, 1.0].
        Combines target audio feature proximity (if audio features exist)
        or source metadata tag alignment (if audio features are absent).
        """
        profile = get_emotion_metadata(emotion_name)
        source = candidate_track.get("source", "")

        base_score = 0.60  # Default moderate compatibility

        # Source alignment boost
        if source == "mood_search":
            base_score = 0.85
        elif source == "favorite_artist":
            # Check mood keyword overlap
            keywords = profile.get("search_keywords", [])
            track_title = candidate_track.get("title", "").lower()
            if any(k in track_title for k in keywords):
                base_score = 0.90
            else:
                base_score = 0.75

        # Scale compatibility by model confidence
        mood_score = base_score * (0.5 + 0.5 * confidence)
        return min(1.0, max(0.0, mood_score))

    def compute_genre_score(self, candidate_track, top_genres):
        """
        Calculates genre match score S_genre(t) in range [0.0, 1.0].
        Checks candidate track genres against user's top genre frequency.
        """
        if not top_genres:
            return 0.50

        track_genres = candidate_track.get("genres", [])
        if not track_genres:
            return 0.50

        max_frequency = max(top_genres.values()) if top_genres.values() else 1
        matches = [top_genres.get(g.lower(), 0) for g in track_genres]
        if matches:
            top_match_freq = max(matches)
            return min(1.0, top_match_freq / max_frequency)

        return 0.20

    def compute_history_score(self, candidate_track, top_tracks):
        """
        Calculates listening history score S_history(t) in range [0.0, 1.0].
        Boosts tracks already in user's top tracks or recently played.
        """
        if not top_tracks:
            return 0.50

        candidate_id = candidate_track.get("id")
        candidate_title = candidate_track.get("title", "").lower()

        for tt in top_tracks:
            if candidate_id and candidate_id == tt.get("id"):
                return 1.0
            if candidate_title and candidate_title == tt.get("title", "").lower():
                return 0.90

        return 0.40

    def compute_popularity_score(self, candidate_track):
        """
        Calculates popularity score S_pop(t) in range [0.0, 1.0].
        """
        pop = candidate_track.get("popularity", 50)
        return min(1.0, max(0.0, pop / 100.0))

    def compute_repetition_penalty(self, candidate_track, past_session_track_ids):
        """
        Applies penalty P_repetition(t) if track was recommended in recent sessions.
        """
        tid = candidate_track.get("id")
        if tid and tid in past_session_track_ids:
            return 0.25  # Deduct 0.25 from overall score
        return 0.0

    def rank_tracks(self, candidate_tracks, emotion_name, confidence, user=None, custom_weights=None):
        """
        Ranks candidate tracks by multi-factor score.
        Returns sorted list of track objects with detailed score breakdowns and human explanation.
        """
        if custom_weights:
            self.weights = custom_weights
            self.normalize_weights()

        # Retrieve user taste profile
        top_artists = []
        top_tracks = []
        top_genres = {}
        past_session_track_ids = set()

        if user:
            taste = UserTasteProfile.query.filter_by(user_id=user.id).first()
            if taste:
                top_artists = taste.top_artists
                top_tracks = taste.top_tracks
                top_genres = taste.top_genres

            # Retrieve recent recommendation track IDs for repetition penalty
            recent_sessions = RecommendationSession.query.filter_by(user_id=user.id)\
                .order_by(RecommendationSession.created_at.desc()).limit(3).all()
            for sess in recent_sessions:
                for rec in sess.recommendations:
                    if "id" in rec:
                        past_session_track_ids.add(rec["id"])

        scored_tracks = []
        for track in candidate_tracks:
            s_artist = self.compute_artist_affinity_score(track, top_artists)
            s_mood = self.compute_mood_compatibility_score(track, emotion_name, confidence)
            s_genre = self.compute_genre_score(track, top_genres)
            s_history = self.compute_history_score(track, top_tracks)
            s_pop = self.compute_popularity_score(track)
            penalty = self.compute_repetition_penalty(track, past_session_track_ids)

            w = self.weights
            total_score = (
                w["artist"] * s_artist +
                w["mood"] * s_mood +
                w["genre"] * s_genre +
                w["history"] * s_history +
                w["popularity"] * s_pop -
                penalty
            )
            final_score = round(min(1.0, max(0.0, total_score)), 4)

            explanation = self.generate_human_explanation(
                track, emotion_name, s_artist, s_mood, s_history
            )

            scored_track = dict(track)
            scored_track.update({
                "score": final_score,
                "score_percent": int(final_score * 100),
                "explanation": explanation,
                "score_breakdown": {
                    "artist_score": round(s_artist, 2),
                    "mood_score": round(s_mood, 2),
                    "genre_score": round(s_genre, 2),
                    "history_score": round(s_history, 2),
                    "popularity_score": round(s_pop, 2),
                    "repetition_penalty": round(penalty, 2),
                }
            })
            scored_tracks.append(scored_track)

        # Sort descending by score
        scored_tracks.sort(key=lambda t: t["score"], reverse=True)
        return scored_tracks

    def generate_human_explanation(self, track, emotion_name, s_artist, s_mood, s_history):
        """
        Constructs a human-friendly rationale string for why the track was recommended.
        """
        artist_name = track["artists"][0] if track.get("artists") else "this artist"
        emotion_cap = emotion_name.capitalize()

        if s_artist >= 0.75 and s_history >= 0.80:
            return f"Recommended because you're feeling {emotion_cap} and {artist_name} is one of your all-time favorite artists."
        elif s_artist >= 0.75:
            return f"Recommended because you frequently listen to {artist_name} and this track matches your {emotion_cap} mood."
        elif s_mood >= 0.80:
            return f"Recommended for its strong energy compatibility with your detected {emotion_cap} expression."
        elif track.get("matched_keyword"):
            return f"Recommended to complement your {emotion_cap} mood with smooth {track['matched_keyword']} vibes."
        else:
            return f"Recommended as a personalized match for your {emotion_cap} listening mood."


def generate_recommendations(candidate_tracks, emotion_name, confidence, user=None, custom_weights=None):
    """
    Convenience function to instantiate engine and generate ranked recommendations.
    """
    engine = RecommendationEngine(weights=custom_weights)
    return engine.rank_tracks(candidate_tracks, emotion_name, confidence, user=user)
