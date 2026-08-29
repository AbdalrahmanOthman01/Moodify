"""
Unit tests for Multi-Factor Recommendation Scoring Engine.
"""
from services.recommendation_service import RecommendationEngine, generate_recommendations


def test_recommendation_scoring_formula():
    """Validates multi-factor score calculation and track ranking logic."""
    engine = RecommendationEngine()

    candidate_tracks = [
        {
            "id": "t1",
            "title": "Blinding Lights",
            "artists": ["The Weeknd"],
            "artist_ids": ["art_weeknd"],
            "popularity": 95,
            "source": "favorite_artist"
        },
        {
            "id": "t2",
            "title": "Generic Track",
            "artists": ["Unknown Artist"],
            "artist_ids": ["art_unknown"],
            "popularity": 40,
            "source": "mood_search"
        }
    ]

    ranked = engine.rank_tracks(candidate_tracks, emotion_name="happy", confidence=0.91)
    assert len(ranked) == 2
    # Favorite artist track should rank higher
    assert ranked[0]["id"] == "t1"
    assert ranked[0]["score"] > ranked[1]["score"]
    assert "explanation" in ranked[0]
