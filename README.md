<div align="center">

  <img src="https://readme-typing-svg.demolab.com?font=Outfit&weight=800&size=40&pause=1000&color=1DB954&center=true&vCenter=true&width=600&height=70&lines=Moodify+AI;Your+Mood.+Your+Music.;PyTorch+CNN+%2B+Spotify+AI" alt="Moodify AI Typing Header" />

  <p align="center">
    <strong>An AI-powered music recommendation system combining computer vision facial emotion recognition with personalized Spotify listening taste.</strong>
  </p>

  <p align="center">
    <a href="#-key-features">Key Features</a> •
    <a href="#-system-architecture">Architecture</a> •
    <a href="#-pytorch-cnn-model">PyTorch AI Model</a> •
    <a href="#-recommendation-engine">Scoring Engine</a> •
    <a href="#-quickstart--installation">Quickstart</a> •
    <a href="#-api-reference">API Reference</a>
  </p>

  <p align="center">
    <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python" />
    <img src="https://img.shields.io/badge/PyTorch-2.0%2B-EE4C2C?style=for-the-badge&logo=pytorch&logoColor=white" alt="PyTorch" />
    <img src="https://img.shields.io/badge/Flask-3.0%2B-000000?style=for-the-badge&logo=flask&logoColor=white" alt="Flask" />
    <img src="https://img.shields.io/badge/OpenCV-4.8%2B-5C3EE8?style=for-the-badge&logo=opencv&logoColor=white" alt="OpenCV" />
    <img src="https://img.shields.io/badge/Spotify-API-1DB954?style=for-the-badge&logo=spotify&logoColor=white" alt="Spotify" />
    <img src="https://img.shields.io/badge/SQLAlchemy-SQLite-003545?style=for-the-badge&logo=sqlite&logoColor=white" alt="SQLite" />
  </p>

</div>

---

## 🎧 Overview

**Moodify AI** is a state-of-the-art web application that analyzes a user's facial expressions in real-time through a webcam feed using a custom **PyTorch Convolutional Neural Network (CNN)** trained from scratch. 

By combining real-time computer vision expression probabilities with **Spotify listening history** (top artists, top tracks, and genre distributions), Moodify AI computes personalized song recommendations tailored to the user's current mood.

```
+----------+      +------------------+      +----------------------+
|   USER   | ---> |  WEBCAM STREAM   | ---> | OPENCV FACE DETECT   |
+----------+      +------------------+      +----------------------+
                                                       |
                                                       v
+------------------+      +------------------+      +----------------------+
| WEB UI / PLAYER  | <--- | SCORING ENGINE   | <--- | PYTORCH CNN MODEL    |
+------------------+      +------------------+      +----------------------+
                                   ^
                                   |
                          +------------------+
                          | SPOTIFY TASTE    |
                          +------------------+
```

---

## ✨ Key Features

- **👁️ PyTorch Facial Expression Studio:**
  - Real-time webcam frame streaming with metered canvas capture.
  - OpenCV Haar Cascade ROI face detection with glowing visual bounding box overlay.
  - PyTorch `EmotionCNN` inference executing on 48×48 grayscale facial crops ($\mu = 0.504854, \sigma = 0.255173$).
  - Recognizes 6 distinct expression classes: `angry`, `fear`, `happy`, `neutral`, `sad`, `surprise`.
  - Expression probability progress breakdown visualization for all 6 emotion classes.

- **🎵 Spotify Web API Integration & Dynamic OAuth:**
  - Spotify OAuth 2.0 Authorization Code Flow supporting dynamic URI host matching.
  - Automatically extracts user's top artists, top tracks, and genre frequency distributions.
  - Dual-mode Client Credentials & OAuth API engine: queries live candidate tracks for favorite artists directly from Spotify servers with zero hardcoded static lists.

- **⚡ Multi-Factor Recommendation Scoring Engine:**
  - Weighted scoring formula balancing detected mood compatibility, artist affinity, genre distribution, listening history, popularity, and repetition penalty.
  - Configurable weight sliders in the Settings UI.
  - Human-friendly rationale explanations for every recommended track.

- **🎨 Spotify Dark Glassmorphism Web Interface:**
  - Glassmorphism design system featuring glowing emotion badges, interactive artist cards, track cards, skeleton loaders, and toast notifications.
  - Embedded Spotify player drawer and direct track playback triggers.

---

## 🧮 PyTorch CNN Model Specifications

The emotion detection model is a custom **4-block Convolutional Neural Network** trained from scratch without transfer learning or pretrained weights.

### Architecture Details (`core/cnn_architecture.py`)

- **Input Dimension:** $1 \times 48 \times 48$ Grayscale image
- **Dataset Normalization:** $\text{Pixel}_{\text{norm}} = \frac{\text{Pixel} - 0.504854}{0.255173}$
- **Block 1:** $\text{Conv2d}(1 \to 64) \to \text{BatchNorm} \to \text{ReLU} \to \text{Conv2d}(64 \to 64) \to \text{BatchNorm} \to \text{ReLU} \to \text{MaxPool2d}(2) \to \text{Dropout}(0.10)$
- **Block 2:** $\text{Conv2d}(64 \to 128) \to \text{BatchNorm} \to \text{ReLU} \to \text{Conv2d}(128 \to 128) \to \text{BatchNorm} \to \text{ReLU} \to \text{MaxPool2d}(2) \to \text{Dropout}(0.15)$
- **Block 3:** $\text{Conv2d}(128 \to 256) \to \text{BatchNorm} \to \text{ReLU} \to \text{Conv2d}(256 \to 256) \to \text{BatchNorm} \to \text{ReLU} \to \text{MaxPool2d}(2) \to \text{Dropout}(0.20)$
- **Block 4:** $\text{Conv2d}(256 \to 512) \to \text{BatchNorm} \to \text{ReLU} \to \text{Conv2d}(512 \to 512) \to \text{BatchNorm} \to \text{ReLU} \to \text{AdaptiveAvgPool2d}(1, 1)$
- **Classifier:** $\text{Linear}(512 \to 256) \to \text{BatchNorm1d} \to \text{Dropout}(0.40) \to \text{Linear}(256 \to 6)$
- **Output Classes:** `["angry", "fear", "happy", "neutral", "sad", "surprise"]`

---

## 📊 Recommendation Scoring Engine Formula

Candidate tracks are ranked using a multi-factor scoring function:

$$S(t) = w_{\text{mood}} S_{\text{mood}}(t) + w_{\text{artist}} S_{\text{artist}}(t) + w_{\text{genre}} S_{\text{genre}}(t) + w_{\text{history}} S_{\text{history}}(t) + w_{\text{pop}} S_{\text{pop}}(t) - P_{\text{repetition}}(t)$$

Where default configurable weights are:
- $w_{\text{mood}} = 0.35$ (Mood Compatibility Score)
- $w_{\text{artist}} = 0.35$ (Artist Affinity Score)
- $w_{\text{genre}} = 0.15$ (Genre Distribution Score)
- $w_{\text{history}} = 0.10$ (Listening History Score)
- $w_{\text{pop}} = 0.05$ (Popularity Score)
- $P_{\text{repetition}} = 0.25$ (Penalty if track was recommended in recent sessions)

---

## 🛠️ Project Structure

```
d:/Work/Coding/Playlist recommender based on mood face detection v2/
│
├── app.py                      # Flask Application Entry Point & Factory
├── config.py                   # Central Configuration & Environment Settings
├── requirements.txt            # Python Dependencies
├── .env                        # Local Environment Secrets (Excluded from Git)
├── .env.example                # Template Environment Variables
├── .gitignore                  # Git Exclusion Definitions
│
├── models/                     # PyTorch Weight Checkpoints
│   └── best_emotion_cnn.pth    # Trained Model Weights (57.8MB)
│
├── core/                       # Core AI & Logic Definitions
│   ├── cnn_architecture.py     # PyTorch EmotionCNN Module Definition
│   └── emotion_mapping.py      # Emotion Audio Profiles & UI Metadata
│
├── database/                   # SQLite Storage Layer
│   ├── db.py                   # SQLAlchemy Initialization
│   └── models.py               # User, SpotifyToken, TasteProfile & Session Models
│
├── services/                   # Business Logic Layer
│   ├── emotion_service.py      # OpenCV Face Detection + PyTorch Inference Engine
│   ├── spotify_service.py      # Spotify Web API & OAuth Client
│   └── recommendation_service.py # Scoring Engine & Explanation Generator
│
├── routes/                     # Blueprint API Controllers & Views
│   ├── auth_routes.py          # Spotify OAuth Login, Callback, Status
│   ├── emotion_routes.py       # POST /api/emotion/detect
│   ├── spotify_routes.py       # User Taste API Endpoints
│   ├── recommendation_routes.py # POST /api/recommendations/generate
│   └── view_routes.py          # HTML Page Views
│
├── templates/                  # HTML5 Templates
│   ├── base.html, index.html, dashboard.html, mood.html
│   └── recommendations.html, profile.html, settings.html
│
├── static/                     # Assets
│   ├── css/ (style.css, components.css, pages/*.css)
│   └── js/ (main.js, camera.js, spotify.js, dashboard.js, recommendations.js)
│
└── tests/                      # Automated Unit & Integration Test Suite
    ├── test_emotion_service.py
    ├── test_recommendation_engine.py
    └── test_api_routes.py
```

---

## ⚡ Quickstart & Installation

### 1. Clone & Setup Environment

```bash
# Create Python Virtual Environment
python -m venv venv

# Activate Virtual Environment (Windows PowerShell)
.\venv\Scripts\Activate.ps1

# Activate Virtual Environment (Linux/macOS)
source venv/bin/activate

# Install Dependencies
pip install -r requirements.txt
```

### 2. Configure Environment Variables (`.env`)

Create a `.env` file in the project root:

```env
FLASK_APP=app.py
FLASK_ENV=development
SECRET_KEY=your_secure_secret_key_here

SPOTIFY_CLIENT_ID=your_spotify_client_id
SPOTIFY_CLIENT_SECRET=your_spotify_client_secret
SPOTIFY_REDIRECT_URI=http://127.0.0.1:5000/api/spotify/callback

DATABASE_URL=sqlite:///instance/moodify.db
MODEL_PATH=models/best_emotion_cnn.pth
```

### 3. Run Automated Tests

```bash
python -m pytest
```

### 4. Start the Application

```bash
python app.py
```

Open your browser and navigate to: **`http://127.0.0.1:5000`**

---

## 📡 API Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/login` | Redirects to Spotify OAuth Consent screen |
| `GET` | `/api/spotify/callback` | Handles Spotify OAuth callback token exchange |
| `GET` | `/api/auth/status` | Returns authentication state and user details |
| `POST` | `/api/emotion/detect` | Expects Base64 image payload; returns expression probabilities & face ROI |
| `GET` | `/api/spotify/top-artists` | Returns user's top Spotify personalization artists |
| `GET` | `/api/spotify/top-tracks` | Returns user's top Spotify tracks |
| `POST` | `/api/recommendations/generate` | Generates ranked recommendations for detected emotion |
| `GET` | `/api/recommendations/history` | Retrieves past recommendation sessions |

---

## 🔒 Privacy & Security

- **In-Memory Camera Processing:** Webcam frames are processed in-memory for real-time inference and are **never saved or stored on disk**.
- **Secret Isolation:** API keys are loaded strictly from environment variables and excluded via `.gitignore`.

---

<div align="center">
  <sub>Built with ❤️ using PyTorch, OpenCV, Flask, and Spotify Web API. &copy; 2026 Moodify AI.</sub>
</div>
