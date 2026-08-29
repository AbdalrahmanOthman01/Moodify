"""
Emotion-to-Audio Mapping Configuration.
Defines target audio attributes (valence, energy, danceability, acousticness, tempo)
and UI presentation metadata (emoji, color palette, human description) per emotion.
"""

EMOTION_PROFILES = {
    "happy": {
        "label": "Happy",
        "emoji": "😊",
        "color": "#FFC107",  # Vibrant Gold / Yellow
        "gradient": "linear-gradient(135deg, #FFE082, #FFB300)",
        "description": "Upbeat, joyful, energetic vibes to match your bright expression.",
        "target_audio_features": {
            "target_valence": 0.85,
            "target_energy": 0.75,
            "target_danceability": 0.75,
            "min_valence": 0.55,
            "min_energy": 0.50,
        },
        "search_keywords": ["happy", "upbeat", "feel good", "dance", "pop"],
    },
    "sad": {
        "label": "Sad",
        "emoji": "😔",
        "color": "#64B5F6",  # Melancholic Soft Blue
        "gradient": "linear-gradient(135deg, #90CAF9, #1E88E5)",
        "description": "Calm, reflective, soothing music for quiet or emotional moments.",
        "target_audio_features": {
            "target_valence": 0.25,
            "target_energy": 0.35,
            "target_acousticness": 0.65,
            "max_valence": 0.45,
            "max_energy": 0.55,
        },
        "search_keywords": ["sad", "acoustic", "melancholy", "chill", "piano"],
    },
    "angry": {
        "label": "Angry",
        "emoji": "😠",
        "color": "#FF5252",  # Intense Crimson Red
        "gradient": "linear-gradient(135deg, #FF8A80, #D32F2F)",
        "description": "High-intensity, powerful tracks to channel heavy energy.",
        "target_audio_features": {
            "target_valence": 0.30,
            "target_energy": 0.85,
            "target_loudness": -4.0,
            "min_energy": 0.70,
        },
        "search_keywords": ["rock", "metal", "hip hop", "intense", "workout"],
    },
    "neutral": {
        "label": "Neutral",
        "emoji": "😐",
        "color": "#B0BEC5",  # Balanced Slate Gray
        "gradient": "linear-gradient(135deg, #CFD8DC, #78909C)",
        "description": "Balanced, smooth listening to accompany a steady focus.",
        "target_audio_features": {
            "target_valence": 0.50,
            "target_energy": 0.50,
            "target_danceability": 0.55,
        },
        "search_keywords": ["lo-fi", "chill", "indie", "ambient", "focus"],
    },
    "fear": {
        "label": "Fear",
        "emoji": "😨",
        "color": "#B388FF",  # Mysterious Deep Violet
        "gradient": "linear-gradient(135deg, #D1C4E9, #673AB7)",
        "description": "Atmospheric, tense, or deeply comforting soundscapes.",
        "target_audio_features": {
            "target_valence": 0.30,
            "target_energy": 0.55,
            "target_acousticness": 0.50,
        },
        "search_keywords": ["cinematic", "ambient", "dark pop", "indie folk"],
    },
    "surprise": {
        "label": "Surprise",
        "emoji": "😮",
        "color": "#FF80AB",  # Electric Pink
        "gradient": "linear-gradient(135deg, #FF4081, #C2185B)",
        "description": "Fresh, dynamic, unexpected rhythm drops to match excitement.",
        "target_audio_features": {
            "target_valence": 0.70,
            "target_energy": 0.80,
            "target_danceability": 0.80,
            "min_energy": 0.60,
        },
        "search_keywords": ["electronic", "hyperpop", "experimental", "dance"],
    },
}


def get_emotion_metadata(emotion_name):
    """
    Returns UI metadata and audio target specs for a detected emotion string.
    Defaults to 'neutral' if emotion is unknown.
    """
    clean_emotion = (emotion_name or "neutral").lower().strip()
    return EMOTION_PROFILES.get(clean_emotion, EMOTION_PROFILES["neutral"])
