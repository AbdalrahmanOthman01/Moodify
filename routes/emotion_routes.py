"""
Emotion Detection API Blueprint.
Receives camera frame images, pre-processes them, and runs PyTorch CNN inference.
"""
import logging
from flask import Blueprint, request, jsonify
from services.emotion_service import detect_emotion
from core.emotion_mapping import get_emotion_metadata

logger = logging.getLogger(__name__)

emotion_bp = Blueprint("emotion", __name__)


@emotion_bp.route("/api/emotion/detect", methods=["POST"])
def api_detect_emotion():
    """
    POST /api/emotion/detect
    Expects JSON payload with key 'image' (Base64 data URI or string).
    Returns detected emotion, confidence score, emotion probabilities, and face ROI box.
    """
    try:
        data = request.get_json(silent=True) or {}
        image_data = data.get("image")

        if not image_data:
            return jsonify({
                "success": False,
                "data": None,
                "error": {
                    "code": "MISSING_IMAGE",
                    "message": "Please provide an image payload in Base64 format."
                }
            }), 400

        # Execute PyTorch Inference
        result = detect_emotion(image_data)
        emotion = result["emotion"]
        confidence = result["confidence"]
        meta = get_emotion_metadata(emotion)

        response_payload = {
            "emotion": emotion,
            "confidence": confidence,
            "confidence_percent": int(confidence * 100),
            "label": meta["label"],
            "emoji": meta["emoji"],
            "color": meta["color"],
            "gradient": meta["gradient"],
            "description": meta["description"],
            "all_probabilities": result["all_probabilities"],
            "face_box": result["face_box"],
            "face_detected": result["face_detected"]
        }

        return jsonify({
            "success": True,
            "data": response_payload,
            "error": None
        }), 200

    except FileNotFoundError as fnf_err:
        logger.error(f"PyTorch model weights file missing: {fnf_err}")
        return jsonify({
            "success": False,
            "data": None,
            "error": {
                "code": "MODEL_FILE_NOT_FOUND",
                "message": "AI model file is missing on server."
            }
        }), 500

    except Exception as e:
        logger.error(f"Emotion detection API exception: {e}", exc_info=True)
        return jsonify({
            "success": False,
            "data": None,
            "error": {
                "code": "INFERENCE_FAILED",
                "message": f"Emotion recognition failed: {str(e)}"
            }
        }), 500
