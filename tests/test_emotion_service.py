"""
Unit tests for PyTorch Emotion Inference Engine.
"""
import numpy as np
import pytest
import torch
from services.emotion_service import get_emotion_engine
from core.cnn_architecture import EmotionCNN


def test_pytorch_model_architecture():
    """Validates EmotionCNN module tensor shape transitions."""
    model = EmotionCNN(num_classes=6)
    dummy_input = torch.randn(2, 1, 48, 48)  # Batch of 2 grayscale 48x48 images
    output = model(dummy_input)
    assert output.shape == (2, 6), f"Expected shape (2, 6), got {output.shape}"


def test_emotion_inference_engine_prediction():
    """Validates end-to-end inference prediction on dummy image array."""
    engine = get_emotion_engine()
    # Create 48x48 synthetic face image array
    dummy_image = np.ones((100, 100, 3), dtype=np.uint8) * 128
    result = engine.predict_emotion(dummy_image)

    assert "emotion" in result
    assert result["emotion"] in ["angry", "fear", "happy", "neutral", "sad", "surprise"]
    assert "confidence" in result
    assert 0.0 <= result["confidence"] <= 1.0
    assert "all_probabilities" in result
    assert len(result["all_probabilities"]) == 6
