/* ==========================================================================
   MOODIFY AI — SPOTIFY PLAYER & EMBED INTEGRATION
   Renders official Spotify track embed player drawer & links
   ========================================================================== */

window.MoodifySpotify = {
  /**
   * Opens Spotify Track Embed Player in bottom drawer
   */
  playTrack: function (trackId, spotifyUrl) {
    const drawer = document.getElementById("spotify-player-drawer");
    const container = document.getElementById("embed-container");

    if (!drawer || !container) {
      if (spotifyUrl) window.open(spotifyUrl, "_blank");
      return;
    }

    if (trackId && !trackId.startsWith("demo_")) {
      // Official Spotify Embed iFrame
      container.innerHTML = `
        <iframe src="https://open.spotify.com/embed/track/${trackId}?utm_source=generator&theme=0" 
                width="100%" height="80" frameborder="0" allowfullscreen="" 
                allow="autoplay; clipboard-write; encrypted-media; fullscreen; picture-in-picture" loading="lazy"></iframe>
      `;
    } else if (spotifyUrl) {
      container.innerHTML = `
        <div style="display: flex; align-items: center; justify-content: space-between; color: var(--text-primary);">
          <span>Playing track via Spotify Web</span>
          <a href="${spotifyUrl}" target="_blank" class="btn btn-primary" style="padding: 0.4rem 1rem;">Open Spotify Player ↗</a>
        </div>
      `;
    }

    drawer.style.display = "block";
  },

  /**
   * Closes bottom player drawer
   */
  closePlayer: function () {
    const drawer = document.getElementById("spotify-player-drawer");
    const container = document.getElementById("embed-container");
    if (drawer) drawer.style.display = "none";
    if (container) container.innerHTML = "";
  },
};

document.addEventListener("DOMContentLoaded", () => {
  const closeBtn = document.getElementById("btn-close-player");
  if (closeBtn) {
    closeBtn.addEventListener("click", window.MoodifySpotify.closePlayer);
  }
});
