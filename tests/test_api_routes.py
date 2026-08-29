"""
Integration tests for Flask API endpoints.
"""
import base64
import io
import pytest
from PIL import Image
from app import create_app


@pytest.fixture
def client():
    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def test_auth_status_endpoint(client):
    """Validates GET /api/auth/status."""
    response = client.get("/api/auth/status")
    assert response.status_code == 200
    json_data = response.get_json()
    assert json_data["success"] is True


def test_emotion_detect_endpoint(client):
    """Validates POST /api/emotion/detect with Base64 payload."""
    # Create 48x48 synthetic image Base64 string
    img = Image.new("RGB", (48, 48), color="white")
    buffered = io.BytesIO()
    img.save(buffered, format="JPEG")
    b64_str = base64.b64encode(buffered.getvalue()).decode("utf-8")

    response = client.post("/api/emotion/detect", json={"image": b64_str})
    assert response.status_code == 200
    json_data = response.get_json()
    assert json_data["success"] is True
    assert "data" in json_data
    assert "emotion" in json_data["data"]


def test_generate_recommendations_endpoint(client):
    """Validates POST /api/recommendations/generate."""
    payload = {
        "emotion": "happy",
        "confidence": 0.88,
    }
    response = client.post("/api/recommendations/generate", json=payload)
    assert response.status_code == 200
    json_data = response.get_json()
    assert json_data["success"] is True
    assert len(json_data["data"]["recommendations"]) > 0
