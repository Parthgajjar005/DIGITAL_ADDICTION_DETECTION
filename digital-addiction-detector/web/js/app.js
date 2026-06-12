/* ═══════════════════════════════════════════════════════════════
   App Router + Global State
   ═══════════════════════════════════════════════════════════════ */

import { initAuth }        from "./auth.js";
import { initOnboarding }  from "./onboarding.js";
import { initDashboard }   from "./dashboard.js";

// ── Global state ─────────────────────────────────────────────────
export const State = {
  user: null,       // { username, name, onboarded, profile }
  onBreak: false,
};

// ── Router ───────────────────────────────────────────────────────
export function navigate(screenId) {
  document.querySelectorAll(".screen").forEach(s => s.classList.remove("active"));
  const target = document.getElementById(screenId);
  if (target) {
    target.classList.add("active");
    target.classList.remove("fade-in");
    void target.offsetWidth; // reflow
    target.classList.add("fade-in");
  }
}

// ── Toast ─────────────────────────────────────────────────────────
export function showToast(msg, duration = 2500) {
  const t = document.getElementById("toast");
  t.textContent = msg;
  t.classList.add("show");
  setTimeout(() => t.classList.remove("show"), duration);
}

// ── Modal ─────────────────────────────────────────────────────────
export function showModal({ title, text, actions }) {
  const overlay = document.getElementById("modal-overlay");
  document.getElementById("modal-title").textContent = title;
  document.getElementById("modal-text").textContent  = text;
  const actionsEl = document.getElementById("modal-actions");
  actionsEl.innerHTML = "";
  actions.forEach(({ label, cls, cb }) => {
    const btn = document.createElement("button");
    btn.className = `btn ${cls || "btn-ghost"}`;
    btn.textContent = label;
    btn.onclick = () => { closeModal(); cb && cb(); };
    actionsEl.appendChild(btn);
  });
  overlay.classList.remove("hidden");
}

export function closeModal() {
  document.getElementById("modal-overlay").classList.add("hidden");
}

// ── Format helpers ────────────────────────────────────────────────
export function fmtTime(seconds) {
  const h = Math.floor(seconds / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  const s = seconds % 60;
  return `${String(h).padStart(2,"0")}:${String(m).padStart(2,"0")}:${String(s).padStart(2,"0")}`;
}

export function fmtHM(seconds) {
  const h = Math.floor(seconds / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  return h ? `${h}h ${m}m` : `${m}m`;
}

// ── Boot ──────────────────────────────────────────────────────────
document.addEventListener("DOMContentLoaded", () => {
  initAuth();
  initOnboarding();
  initDashboard();
  navigate("screen-login");
  document.getElementById("modal-overlay")
    .addEventListener("click", e => { if (e.target.id === "modal-overlay") closeModal(); });
});
