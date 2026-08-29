/* ==========================================================================
   MOODIFY AI — DASHBOARD CONTROLLER
   Binds recommended songs and top favorite artists to dashboard widgets
   ========================================================================== */

document.addEventListener("DOMContentLoaded", () => {
  loadDashboardData();

  const refreshBtn = document.getElementById("btn-refresh-dashboard");
  if (refreshBtn) {
    refreshBtn.addEventListener("click", () => {
      refreshBtn.disabled = true;
      refreshBtn.textContent = "🔄 Syncing...";
      loadDashboardData().finally(() => {
        refreshBtn.disabled = false;
        refreshBtn.textContent = "🔄 Refresh Taste Data";
        window.showToast("Dashboard data synced with Spotify.", "success");
      });
    });
  }
});

async function loadDashboardData() {
  await Promise.all([loadDashboardSongs(), loadDashboardArtists()]);
}

async function loadDashboardSongs() {
  const gridEl = document.getElementById("dashboard-song-grid");
  if (!gridEl) return;

  try {
    // 1. Check if latest recommendations exist in sessionStorage
    const storedStr = sessionStorage.getItem("latest_recs");
    let tracks = [];

    if (storedStr) {
      const stored = JSON.parse(storedStr);
      tracks = stored.recommendations || [];
    }

    // 2. Fetch default top tracks if session empty
    if (tracks.length === 0) {
      const res = await fetch("/api/spotify/top-tracks");
      const json = await res.json();
      if (json.success) tracks = json.data.top_tracks || [];
    }

    renderSongGrid(gridEl, tracks.slice(0, 6));
  } catch (err) {
    console.error("Dashboard songs load error:", err);
  }
}

async function loadDashboardArtists() {
  const listEl = document.getElementById("dashboard-artist-list");
  if (!listEl) return;

  try {
    const res = await fetch("/api/spotify/top-artists");
    const json = await res.json();
    if (json.success) {
      const artists = json.data.top_artists || [];
      renderArtistList(listEl, artists.slice(0, 5));
    }
  } catch (err) {
    console.error("Dashboard artists load error:", err);
  }
}

function renderSongGrid(container, tracks) {
  if (!tracks || tracks.length === 0) {
    container.innerHTML = `<p style="color: var(--text-muted);">No recommendations generated yet. Head to 'Detect Mood' to get started!</p>`;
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
        ${t.score_percent ? `<span class="score-tag">⚡ ${t.score_percent}% Match</span>` : ""}
      </div>
      <div class="song-actions">
        <a href="${t.spotify_url || '#'}" target="_blank" style="font-size: 0.8rem; color: var(--spotify-green);">Spotify ↗</a>
      </div>
    </div>
  `
    )
    .join("");
}

function renderArtistList(container, artists) {
  if (!artists || artists.length === 0) {
    container.innerHTML = `<p style="color: var(--text-muted);">No top artists retrieved.</p>`;
    return;
  }

  container.innerHTML = artists
    .map(
      (art) => `
    <div class="artist-item">
      <img src="${art.image || 'https://i.scdn.co/image/ab6761610000e5eb214c3ccd014f40545932d365'}" class="artist-img" alt="${art.name}">
      <div>
        <div class="artist-name">${art.name}</div>
        <div class="artist-genre">${(art.genres || []).slice(0, 2).join(", ") || "Popular Artist"}</div>
      </div>
    </div>
  `
    )
    .join("");
}
