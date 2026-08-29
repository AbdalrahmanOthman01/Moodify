/* ==========================================================================
   MOODIFY AI — WEBCAM & FACIAL EXPRESSION CONTROLLER
   Manages webcam stream, frame capture, Flask API calls, and face ROI overlay
   ========================================================================== */

document.addEventListener("DOMContentLoaded", () => {
  const video = document.getElementById("webcam-video");
  const canvas = document.getElementById("capture-canvas");
  const placeholder = document.getElementById("camera-placeholder");
  const faceBox = document.getElementById("face-box");

  const btnStart = document.getElementById("btn-start-camera");
  const btnToggle = document.getElementById("btn-toggle-camera");
  const btnCapture = document.getElementById("btn-capture-now");
  const btnGenerateMusic = document.getElementById("btn-generate-music");

  let mediaStream = null;
  let isStreaming = false;
  let autoDetectTimer = null;

  if (!video) return;

  // 1. Start Camera
  async function startCamera() {
    try {
      mediaStream = await navigator.mediaDevices.getUserMedia({
        video: { width: { ideal: 640 }, height: { ideal: 480 }, facingMode: "user" },
        audio: false,
      });

      video.srcObject = mediaStream;
      await video.play();

      isStreaming = true;
      placeholder.style.display = "none";
      btnToggle.style.display = "inline-flex";
      btnCapture.style.display = "inline-flex";
      if (btnStart) btnStart.style.display = "none";

      window.showToast("Webcam connected successfully.", "success");

      // Initial expression detection after video starts
      setTimeout(captureAndAnalyze, 800);
      // Auto meter expression every 3 seconds
      autoDetectTimer = setInterval(captureAndAnalyze, 3000);
    } catch (err) {
      console.error("Camera access error:", err);
      window.showToast("Could not access webcam. Please check browser permissions.", "error");
    }
  }

  // 2. Stop Camera
  function stopCamera() {
    if (mediaStream) {
      mediaStream.getTracks().forEach((track) => track.stop());
      mediaStream = null;
    }
    video.srcObject = null;
    isStreaming = false;
    placeholder.style.display = "block";
    btnToggle.style.display = "none";
    btnCapture.style.display = "none";
    if (btnStart) btnStart.style.display = "inline-flex";

    if (faceBox) faceBox.style.display = "none";
    if (autoDetectTimer) clearInterval(autoDetectTimer);

    window.showToast("Webcam stopped.", "info");
  }

  // 3. Capture Frame & Send to PyTorch API Endpoint
  async function captureAndAnalyze() {
    if (!isStreaming || video.videoWidth === 0) return;

    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    const ctx = canvas.getContext("2d");
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

    // Convert frame to Base64 image
    const base64Data = canvas.toDataURL("image/jpeg", 0.85);

    try {
      const response = await fetch("/api/emotion/detect", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ image: base64Data }),
      });

      const json = await response.json();
      if (json.success && json.data) {
        updateUIWithDetection(json.data);
      }
    } catch (err) {
      console.warn("Expression detection error:", err);
    }
  }

  // 4. Update UI with Detection Results
  function updateUIWithDetection(data) {
    const { emotion, confidence_percent, label, emoji, color, description, all_probabilities, face_box } = data;

    // Update global state
    window.MoodifyApp.currentEmotion = emotion;
    window.MoodifyApp.currentConfidence = data.confidence;
    window.MoodifyApp.allProbabilities = all_probabilities;

    // Update UI elements
    document.getElementById("result-emoji").textContent = emoji;
    document.getElementById("result-emotion-label").textContent = label;
    document.getElementById("result-description").textContent = description;
    document.getElementById("result-confidence-val").textContent = `${confidence_percent}%`;

    const confBar = document.getElementById("result-confidence-bar");
    if (confBar) {
      confBar.style.width = `${confidence_percent}%`;
      confBar.style.backgroundColor = color;
    }

    // Update emotion class probabilities breakdown
    if (all_probabilities) {
      Object.keys(all_probabilities).forEach((cls) => {
        const prob = Math.round(all_probabilities[cls] * 100);
        const bar = document.getElementById(`prob-${cls}`);
        const val = document.getElementById(`val-${cls}`);
        if (bar) bar.style.width = `${prob}%`;
        if (val) val.textContent = `${prob}%`;
      });
    }

    // Draw face bounding box overlay if face detected
    if (face_box && faceBox) {
      const vW = video.videoWidth;
      const vH = video.videoHeight;
      const cW = video.clientWidth;
      const cH = video.clientHeight;

      const scaleX = cW / vW;
      const scaleY = cH / vH;

      // Note: Video is mirrored (scaleX(-1)), adjust X offset
      const mirroredX = vW - (face_box.x + face_box.width);

      faceBox.style.left = `${mirroredX * scaleX}px`;
      faceBox.style.top = `${face_box.y * scaleY}px`;
      faceBox.style.width = `${face_box.width * scaleX}px`;
      faceBox.style.height = `${face_box.height * scaleY}px`;
      faceBox.style.display = "block";
    } else if (faceBox) {
      faceBox.style.display = "none";
    }

    if (btnGenerateMusic) btnGenerateMusic.disabled = false;
  }

  // Event Listeners
  if (btnStart) btnStart.addEventListener("click", startCamera);
  if (btnToggle) btnToggle.addEventListener("click", stopCamera);
  if (btnCapture) btnCapture.addEventListener("click", captureAndAnalyze);

  if (btnGenerateMusic) {
    btnGenerateMusic.addEventListener("click", async () => {
      if (!window.MoodifyApp.currentEmotion) {
        window.showToast("Please capture a valid emotion expression first.", "error");
        return;
      }

      btnGenerateMusic.disabled = true;
      btnGenerateMusic.textContent = "⏳ Generating Recommendations...";

      try {
        const storedWeights = JSON.parse(localStorage.getItem("moodify_custom_weights") || "null");

        const res = await fetch("/api/recommendations/generate", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            emotion: window.MoodifyApp.currentEmotion,
            confidence: window.MoodifyApp.currentConfidence,
            all_probabilities: window.MoodifyApp.allProbabilities || {},
            custom_weights: storedWeights,
          }),
        });

        const json = await res.json();
        if (json.success && json.data) {
          sessionStorage.setItem("latest_recs", JSON.stringify(json.data));
          window.location.href = "/recommendations";
        } else {
          window.showToast("Recommendation generation failed.", "error");
        }
      } catch (err) {
        console.error("Failed to generate music recommendations:", err);
        window.showToast("Could not generate recommendations.", "error");
      } finally {
        btnGenerateMusic.disabled = false;
        btnGenerateMusic.textContent = "🎵 Discover Music For This Mood";
      }
    });
  }
});
