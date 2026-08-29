/* ==========================================================================
   MOODIFY AI — GLOBAL JAVASCRIPT CONTROLLER
   Global Toast System, Shared App State, & Helpers
   ========================================================================== */

window.MoodifyApp = {
  currentEmotion: null,
  currentConfidence: 0,
  currentRecommendations: [],
  userProfile: null,
};

/**
 * Displays global toast notification
 */
window.showToast = function (message, type = "info") {
  const container = document.getElementById("toast-container");
  if (!container) return;

  const toast = document.createElement("div");
  toast.className = `toast ${type}`;

  const icon = type === "success" ? "✅" : type === "error" ? "⚠️" : "ℹ️";
  toast.innerHTML = `<span>${icon}</span><span>${message}</span>`;

  container.appendChild(toast);

  setTimeout(() => {
    toast.style.opacity = "0";
    toast.style.transform = "translateX(100%)";
    toast.style.transition = "all 0.3s ease";
    setTimeout(() => toast.remove(), 300);
  }, 4000);
};

// Check authentication status on boot
document.addEventListener("DOMContentLoaded", async () => {
  try {
    const res = await fetch("/api/auth/status");
    const json = await res.json();
    if (json.success && json.authenticated) {
      window.MoodifyApp.userProfile = json.user;
    }
  } catch (err) {
    console.warn("Could not check auth status:", err);
  }
});
