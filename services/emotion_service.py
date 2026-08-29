"""
Emotion Service Module.
Handles OpenCV Face Detection and PyTorch EmotionCNN inference.
Loads model once into memory and provides robust CPU/GPU fallback.
"""
import base64
import logging
import os
import io
import numpy as np
import cv2
from PIL import Image
import torch
import torch.nn.functional as F

from config import Config
from core.cnn_architecture import EmotionCNN

logger = logging.getLogger(__name__)


class EmotionInferenceEngine:
    """Singleton Inference Engine for Emotion Detection."""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(EmotionInferenceEngine, cls).__new__(cls)
            cls._instance.initialized = False
        return cls._instance

    def __init__(self):
        if self.initialized:
            return

        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.model = None
        self.face_cascade = None
        self.classes = Config.EMOTION_CLASSES
        self.image_size = Config.IMAGE_SIZE
        self.mean = Config.DATASET_MEAN
        self.std = Config.DATASET_STD

        self.load_model()
        self.load_face_detector()
        self.initialized = True

    def load_model(self):
        """Loads trained PyTorch weights into EmotionCNN model."""
        model_path = Config.MODEL_PATH
        if not os.path.exists(model_path):
            logger.error(f"PyTorch model file not found at: {model_path}")
            raise FileNotFoundError(f"Model file missing: {model_path}")

        try:
            self.model = EmotionCNN(num_classes=len(self.classes))
            checkpoint = torch.load(model_path, map_location=self.device)
            if isinstance(checkpoint, dict) and "model_state_dict" in checkpoint:
                state_dict = checkpoint["model_state_dict"]
            else:
                state_dict = checkpoint
            self.model.load_state_dict(state_dict)
            self.model.to(self.device)
            self.model.eval()
            logger.info(f"Successfully loaded PyTorch EmotionCNN on device: {self.device}")
        except Exception as e:
            logger.error(f"Failed to load PyTorch model weights: {e}")
            raise RuntimeError(f"Model initialization error: {e}")

    def load_face_detector(self):
        """Loads OpenCV Haar Cascade Face Detector."""
        try:
            cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
            self.face_cascade = cv2.CascadeClassifier(cascade_path)
            logger.info("Loaded OpenCV Haar Cascade face detector.")
        except Exception as e:
            logger.warning(f"Could not load Haar cascade: {e}. Fallback to direct full-frame crop.")
            self.face_cascade = None

    def decode_image(self, input_image):
        """
        Converts Base64 data URL string, bytes, or numpy array to OpenCV BGR image.
        """
        if isinstance(input_image, np.ndarray):
            return input_image

        if isinstance(input_image, str):
            # Strip data URI header if present (e.g. 'data:image/jpeg;base64,...')
            if "," in input_image:
                input_image = input_image.split(",")[1]
            image_bytes = base64.b64decode(input_image)
        elif isinstance(input_image, (bytes, bytearray)):
            image_bytes = input_image
        else:
            raise ValueError("Unsupported image input type.")

        pil_image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        open_cv_image = np.array(pil_image)
        # Convert RGB to BGR for OpenCV
        return cv2.cvtColor(open_cv_image, cv2.COLOR_RGB2BGR)

    def extract_face_roi(self, cv_image):
        """
        Detects primary face bounding box using OpenCV.
        Returns cropped face ROI, or full image if no face is detected.
        """
        if self.face_cascade is None or cv_image is None:
            return cv_image, None

        gray = cv2.cvtColor(cv_image, cv2.COLOR_BGR2GRAY)
        faces = self.face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(30, 30)
        )

        if len(faces) > 0:
            # Select largest face area
            faces = sorted(faces, key=lambda rect: rect[2] * rect[3], reverse=True)
            x, y, w, h = faces[0]
            # Add subtle padding around face ROI if bounds allow
            h_img, w_img = cv_image.shape[:2]
            pad_x = int(w * 0.05)
            pad_y = int(h * 0.05)
            x1 = max(0, x - pad_x)
            y1 = max(0, y - pad_y)
            x2 = min(w_img, x + w + pad_x)
            y2 = min(h_img, y + h + pad_y)

            crop = cv_image[y1:y2, x1:x2]
            bbox = {"x": int(x), "y": int(y), "width": int(w), "height": int(h)}
            return crop, bbox

        # Return full frame if face detection fails
        return cv_image, None

    def preprocess_tensor(self, roi_image):
        """
        Preprocesses facial crop matching Phase 4 exact training steps:
        1. Grayscale ('L')
        2. Resize to 48x48
        3. Convert to float32 [0, 1]
        4. Normalize (pixel - 0.504854) / 0.255173
        5. Expand dims (1, 1, 48, 48)
        """
        if len(roi_image.shape) == 3:
            gray = cv2.cvtColor(roi_image, cv2.COLOR_BGR2GRAY)
        else:
            gray = roi_image

        resized = cv2.resize(gray, (self.image_size, self.image_size), interpolation=cv2.INTER_AREA)

        # Scale to [0.0, 1.0]
        arr = resized.astype(np.float32) / 255.0

        # Apply exact Phase 4 Normalization
        normalized = (arr - self.mean) / self.std

        # Shape: (1, 1, 48, 48)
        tensor = torch.from_numpy(normalized).unsqueeze(0).unsqueeze(0).to(self.device)
        return tensor

    @torch.inference_mode()
    def predict_emotion(self, input_image):
        """
        End-to-end emotion prediction from image input.
        Returns dict containing detected emotion, confidence score, all probabilities, and face bbox.
        """
        cv_img = self.decode_image(input_image)
        roi_img, bbox = self.extract_face_roi(cv_img)
        tensor = self.preprocess_tensor(roi_img)

        # PyTorch Model Forward Pass
        logits = self.model(tensor)
        probabilities = F.softmax(logits, dim=1).squeeze(0).cpu().numpy()

        best_idx = int(np.argmax(probabilities))
        detected_emotion = self.classes[best_idx]
        confidence = float(probabilities[best_idx])

        probs_dict = {
            cls: float(prob) for cls, prob in zip(self.classes, probabilities)
        }

        return {
            "emotion": detected_emotion,
            "confidence": round(confidence, 4),
            "all_probabilities": probs_dict,
            "face_box": bbox,
            "face_detected": bbox is not None
        }


# Global singleton instance interface
_engine = None


def get_emotion_engine():
    global _engine
    if _engine is None:
        _engine = EmotionInferenceEngine()
    return _engine


def detect_emotion(image_input):
    """
    Public helper function to detect emotion from image input.
    """
    engine = get_emotion_engine()
    return engine.predict_emotion(image_input)
