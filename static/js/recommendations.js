/* ==========================================================================
   MOODIFY AI — RECOMMENDATIONS PAGE CONTROLLER
   Manages full song feed, emotion filter chips, and track explanations
   ========================================================================== */

document.addEventListener("DOMContentLoaded", () => {
  let allRecommendations = [];

  loadRecommendationsPage();

  // Emotion filter chips listener
  const filterChips = document.querySelectorAll(".filter-chip");
  filterChips.forEach((chip) => {
    chip.addEventListener("click", () => {
      filterChips.forEach((c) => c.classList.remove("active"));
      chip.classList.add("active");

      const emotionFilter = chip.getAttribute("data-emotion");
      filterAndRender(emotionFilter);
    });
  });

  async function loadRecommendationsPage() {
    const gridEl = document.getElementById("recommendations-song-grid");
    if (!gridEl) return;

    // Check stored recommendations from recent webcam analysis
    const storedStr = sessionStorage.getItem("latest_recs");
    if (storedStr) {
      try {
        const stored = JSON.parse(storedStr);
        allRecommendations = stored.recommendations || [];
        updateHeaderMetadata(stored.detected_emotion, stored.emotion_confidence);
        renderFullRecommendations(gridEl, allRecommendations);
        return;
      } catch (e) {
        console.warn("Session recs parse error:", e);
      }
    }

    // Fallback: Generate default recommendations for 'happy' mood
    try {
      const res = await fetch("/api/recommendations/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ emotion: "happy", confidence: 0.90 }),
      });
      const json = await res.json();
      if (json.success && json.data) {
        allRecommendations = json.data.recommendations || [];
        updateHeaderMetadata("happy", 0.90);
        renderFullRecommendations(gridEl, allRecommendations);
      }
    } catch (err) {
      console.error("Recommendations load error:", err);
      gridEl.innerHTML = `<p style="color: var(--text-muted);">Failed to load recommendations.</p>`;
    }
  }

  function updateHeaderMetadata(emotion, confidence) {
    const titleEl = document.getElementById("recs-mood-title");
    const subEl = document.getElementById("recs-mood-subtitle");
    if (titleEl) {
      titleEl.innerHTML = `Recommended For <span style="color: var(--spotify-green);">${emotion.toUpperCase()}</span> Mood`;
    }
    if (subEl) {
      subEl.textContent = `Generated with ${Math.round(confidence * 100)}% expression confidence based on your Spotify artist taste.`;
    }
  }

  function filterAndRender(emotionFilter) {
    const gridEl = document.getElementById("recommendations-song-grid");
    if (emotionFilter === "all") {
      renderFullRecommendations(gridEl, allRecommendations);
    } else {
      // Filter candidates matching emotion keywords
      const filtered = allRecommendations.filter((t) =>
        t.explanation.toLowerCase().includes(emotionFilter)
      );
      renderFullRecommendations(gridEl, filtered.length > 0 ? filtered : allRecommendations);
    }
  }

  function renderFullRecommendations(container, tracks) {
    if (!tracks || tracks.length === 0) {
      container.innerHTML = `<p style="color: var(--text-muted);">No tracks matched this filter.</p>`;
      return;
    }

    container.innerHTML = tracks
      .map(
        (t) => `
      <div class="song-card">
        <div class="song-cover-wrapper">
          <img src="${t.album_image || 'https://i.scdn.co/image/ab67616d0000b2738863771d230a263324d7756f'}" class="song-cover" alt="${t.title}">
          <div class="play-overlay">
            <div class="play-btn-circle" onclick="window.MoodifySpotify.playTrack('${t.id}', '${t.spotify_url}')">▶</div>
          </div>
        </div>
        <div class="song-info">
          <div class="song-title" title="${t.title}">${t.title}</div>
          <div class="song-artist">${(t.artists || []).join(", ")}</div>
          <span class="score-tag">⚡ ${t.score_percent}% Match Score</span>
          <p class="song-explanation">${t.explanation}</p>
        </div>
        <div class="song-actions">
          <button class="btn btn-primary" style="padding: 0.35rem 0.8rem; font-size: 0.8rem;" onclick="window.MoodifySpotify.playTrack('${t.id}', '${t.spotify_url}')">
            ▶ Play
          </button>
          <a href="${t.spotify_url || '#'}" target="_blank" style="font-size: 0.8rem; color: var(--spotify-green);">Open Spotify ↗</a>
        </div>
      </div>
    `
      )
      .join("");
  }
});
