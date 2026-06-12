/* ═══════════════════════════════════════════════════════════════
   Dashboard · History · Settings
   ═══════════════════════════════════════════════════════════════ */

import { API }                              from "./api.js";
import { navigate, showToast, showModal, State, fmtTime, fmtHM } from "./app.js";
import { startQuiz }                        from "./onboarding.js";

let _pollTimer = null;
let _tipTimer  = null;
let _tipIndex  = 0;

const TIPS = [
  ["💡", "Try the 20-20-20 rule: every 20 min, look 20 feet away for 20 seconds."],
  ["📵", "Put your phone face-down during meals to reduce temptation."],
  ["🎨", "Replace scrolling time with a creative hobby — drawing, music, writing."],
  ["🌙", "Charge your phone outside the bedroom for better sleep quality."],
  ["🧘", "5 minutes of mindful breathing beats 5 minutes of mindless scrolling."],
  ["👥", "Be present in conversations — your attention is a gift to others."],
  ["⏰", "Set a phone curfew: no screens 1 hour before bed."],
  ["🚶", "A short walk without your phone resets your mind better than any app."],
  ["🔕", "Turn off non-essential notifications — your focus will thank you."],
  ["📚", "Replace one social media session with 10 pages of a book."],
];

// App icons map (best-effort)
const APP_ICONS = {
  chrome: "🌐", firefox: "🦊", msedge: "🌀", opera: "🔴",
  code: "💻", "code - insiders": "💻", pycharm64: "🐍", idea64: "☕",
  discord: "💬", slack: "💼", teams: "📞", zoom: "📹",
  spotify: "🎵", vlc: "🎬", netflix: "🎬",
  explorer: "📁", notepad: "📝", calculator: "🔢",
  whatsapp: "💬", telegram: "✈️",
  default: "📱",
};

function appIcon(name) {
  const key = name.toLowerCase();
  for (const [k, v] of Object.entries(APP_ICONS)) {
    if (key.includes(k)) return v;
  }
  return APP_ICONS.default;
}

export function initDashboard() {
  document.getElementById("btn-break").addEventListener("click", takeBreak);
  document.getElementById("btn-go-history").addEventListener("click", goHistory);
  document.getElementById("btn-go-settings").addEventListener("click", goSettings);
  document.getElementById("btn-logout").addEventListener("click", doLogout);
  document.getElementById("btn-history-back").addEventListener("click", () => navigate("screen-dashboard"));
  document.getElementById("btn-settings-back").addEventListener("click", () => navigate("screen-dashboard"));
  document.getElementById("btn-logout-settings").addEventListener("click", doLogout);
  document.getElementById("btn-retake-quiz").addEventListener("click", () => {
    navigate("screen-dashboard");
    startQuiz();
  });

  const warnSlider   = document.getElementById("warn-slider");
  const dangerSlider = document.getElementById("danger-slider");
  warnSlider.addEventListener("input",  () => { document.getElementById("warn-val").textContent   = warnSlider.value + "h"; });
  dangerSlider.addEventListener("input",() => { document.getElementById("danger-val").textContent = dangerSlider.value + "h"; });
  warnSlider.addEventListener("change",   saveSettings);
  dangerSlider.addEventListener("change", saveSettings);
}

export function startDashboard() {
  const u = State.user;
  document.getElementById("settings-account").textContent = `👤  ${u.name} (@${u.username})`;
  const p  = u.profile || {};
  const wh = p.warning_hours || 2;
  const dh = p.danger_hours  || 4;
  document.getElementById("warn-slider").value   = wh;
  document.getElementById("danger-slider").value = dh;
  document.getElementById("warn-val").textContent   = wh + "h";
  document.getElementById("danger-val").textContent = dh + "h";
  navigate("screen-dashboard");
  startPolling();
  rotateTip();
  _tipTimer = setInterval(rotateTip, 25000);
}

// ── Polling ───────────────────────────────────────────────────────
function startPolling() {
  stopPolling();
  poll();
  _pollTimer = setInterval(poll, 1000);
}
function stopPolling() {
  if (_pollTimer) { clearInterval(_pollTimer); _pollTimer = null; }
}

async function poll() {
  if (!State.user) return;
  try {
    const d = await API.status(State.user.username);
    updateDashboard(d);
  } catch { /* server starting */ }
}

function updateDashboard(d) {
  const status = d.status;
  const clock  = document.getElementById("dash-clock");
  clock.textContent = fmtTime(d.total);
  clock.className   = "big-clock" + (status === "warning" ? " warn" : status === "danger" ? " danger" : "");

  const badge  = document.getElementById("dash-badge");
  const labels = { safe: "● Healthy", warning: "⚠ Warning", danger: "🚨 Danger" };
  badge.textContent = labels[status];
  badge.className   = `badge ${status === "warning" ? "warn" : status}`;

  const fill = document.getElementById("dash-progress");
  fill.style.width = d.progress + "%";
  fill.className   = "progress-fill" + (status === "warning" ? " warn" : status === "danger" ? " danger" : "");

  const sm = Math.floor(d.session / 60), ss = d.session % 60;
  const sh = Math.floor(sm / 60), smm = sm % 60;
  document.getElementById("stat-session").textContent = sh ? `${sh}:${String(smm).padStart(2,"0")}` : `${smm}:${String(ss).padStart(2,"0")}`;
  document.getElementById("stat-streak").textContent  = d.streak + " days";
  document.getElementById("stat-limit").textContent   = fmtHM(d.limit);
  document.getElementById("dash-greeting").textContent = d.greeting + " 👋";
  document.getElementById("dash-name").textContent     = State.user.name;

  const pct = d.progress;
  let insight = "You're doing great today! 🌟";
  if (pct >= 100)     insight = "Limit reached. Please take a real break now 🛑";
  else if (pct >= 75) insight = "Almost at your limit! Step away soon 🚨";
  else if (pct >= 50) insight = "Halfway there — stay mindful 👀";
  else if (pct >= 25) insight = "Good pace. Keep it balanced 💪";
  document.getElementById("dash-insight").textContent = insight;

  // Top apps (Digital Wellbeing style)
  if (d.top_apps && d.top_apps.length) renderTopApps(d.top_apps, d.limit);

  // Alert once per level
  const prevLevel = parseInt(clock.dataset.level || "0");
  const newLevel  = status === "danger" ? 2 : status === "warning" ? 1 : 0;
  if (newLevel > prevLevel) {
    clock.dataset.level = newLevel;
    triggerAlert(newLevel, d.total);
  }
}

function renderTopApps(apps, limitSeconds) {
  const container = document.getElementById("top-apps-list");
  if (!container) return;
  const maxSecs = Math.max(...apps.map(a => a.seconds), 1);
  container.innerHTML = apps.map(({ name, seconds }) => {
    const pct   = Math.round(seconds / maxSecs * 100);
    const icon  = appIcon(name);
    const label = fmtHM(seconds);
    const cls   = seconds >= limitSeconds ? "danger" : seconds >= limitSeconds * 0.5 ? "warn" : "";
    const display = name.charAt(0).toUpperCase() + name.slice(1);
    return `
      <div class="app-usage-row">
        <span class="app-icon">${icon}</span>
        <div class="app-info">
          <div class="app-name-row">
            <span class="app-name">${display}</span>
            <span class="app-time ${cls}">${label}</span>
          </div>
          <div class="progress-track" style="height:4px;margin-top:4px">
            <div class="progress-fill ${cls}" style="width:${pct}%"></div>
          </div>
        </div>
      </div>`;
  }).join("");
}

function triggerAlert(level, totalSeconds) {
  const h = Math.floor(totalSeconds / 3600);
  const m = Math.floor((totalSeconds % 3600) / 60);
  const msgs = {
    1: { title: "⚠️ Screen Time Warning",   text: `You've been on screen for ${h}h ${m}m today.\nYour eyes and mind deserve a rest.` },
    2: { title: "🚨 High Screen Time Alert", text: `Critical: ${h}h ${m}m of screen time!\nSeriously — put the phone down for a bit.` },
  };
  const msg = msgs[level];
  if (!msg) return;
  showModal({
    title: msg.title, text: msg.text,
    actions: [
      { label: "Dismiss",       cls: "btn-ghost" },
      { label: "Take Break 🌿", cls: "btn-primary", cb: takeBreak },
    ],
  });
}

// ── Break ─────────────────────────────────────────────────────────
async function takeBreak() {
  stopPolling();
  await API.startBreak(State.user.username);
  showModal({
    title: "Break Time 🌿",
    text:  "Great choice! Step away, stretch, and rest your eyes.\nTracking is paused.",
    actions: [{ label: "Resume Tracking", cls: "btn-primary", cb: resumeTracking }],
  });
}
async function resumeTracking() {
  await API.endBreak(State.user.username);
  startPolling();
  showToast("Welcome back! Tracking resumed 🔄");
}

// ── History ───────────────────────────────────────────────────────
async function goHistory() {
  navigate("screen-history");
  try {
    const d = await API.history(State.user.username);
    renderHistory(d);
  } catch { showToast("Could not load history."); }
}

function renderHistory(d) {
  document.getElementById("hist-streak").textContent = `${d.streak} day streak 🔥`;
  document.getElementById("hist-avg").textContent    = fmtHM(d.avg_seconds);

  const chart  = document.getElementById("bar-chart");
  chart.innerHTML = "";
  const maxVal = Math.max(...d.weekly.map(w => w.seconds), 1);
  const limit  = (State.user.profile?.danger_hours || 4) * 3600;

  d.weekly.forEach(({ day, seconds }) => {
    const ratio = seconds / maxVal;
    const cls   = seconds >= limit ? "danger" : seconds >= limit * 0.5 ? "warn" : "";
    const h = Math.floor(seconds / 3600), m = Math.floor((seconds % 3600) / 60);
    const col = document.createElement("div");
    col.className = "bar-col";
    col.innerHTML = `
      <div class="bar-val">${h ? h+"h" : m ? m+"m" : "—"}</div>
      <div class="bar-track"><div class="bar-fill ${cls}" style="height:0%"></div></div>
      <div class="bar-day">${day}</div>`;
    chart.appendChild(col);
    requestAnimationFrame(() => setTimeout(() => {
      col.querySelector(".bar-fill").style.height = (ratio * 100) + "%";
    }, 50));
  });

  // Top apps in history
  if (d.top_apps) {
    const limit2 = (State.user.profile?.danger_hours || 4) * 3600;
    renderTopApps(d.top_apps, limit2);
    const el = document.getElementById("hist-top-apps");
    if (el) el.style.display = "block";
  }
}

// ── Settings ──────────────────────────────────────────────────────
function goSettings() { navigate("screen-settings"); }

async function saveSettings() {
  const w = parseFloat(document.getElementById("warn-slider").value);
  const d = parseFloat(document.getElementById("danger-slider").value);
  const safeD = Math.max(d, w + 0.5);
  document.getElementById("danger-slider").value = safeD;
  document.getElementById("danger-val").textContent = safeD + "h";
  try {
    await API.saveSettings(State.user.username, w, safeD);
    if (State.user.profile) { State.user.profile.warning_hours = w; State.user.profile.danger_hours = safeD; }
    showToast("Settings saved ✓");
  } catch { showToast("Could not save settings."); }
}

// ── Logout ────────────────────────────────────────────────────────
async function doLogout() {
  showModal({
    title: "Sign Out",
    text:  "Are you sure you want to sign out?",
    actions: [
      { label: "Cancel",   cls: "btn-ghost" },
      { label: "Sign Out", cls: "btn-danger", cb: confirmLogout },
    ],
  });
}
async function confirmLogout() {
  stopPolling();
  clearInterval(_tipTimer);
  await API.logout(State.user.username);
  State.user = null;
  document.getElementById("dash-clock").dataset.level = "0";
  document.getElementById("login-username").value = "";
  document.getElementById("login-password").value = "";
  document.getElementById("login-error").textContent = "";
  navigate("screen-login");
  showToast("Signed out. See you soon! 👋");
}

// ── Tips ──────────────────────────────────────────────────────────
function rotateTip() {
  _tipIndex = (_tipIndex + 1) % TIPS.length;
  const [emoji, text] = TIPS[_tipIndex];
  const card = document.getElementById("tip-card");
  card.style.opacity = "0";
  setTimeout(() => {
    document.getElementById("tip-emoji").textContent = emoji;
    document.getElementById("tip-text").textContent  = text;
    card.style.opacity = "1";
    card.style.transition = "opacity 0.4s ease";
  }, 300);
}
