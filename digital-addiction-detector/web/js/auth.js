/* ═══════════════════════════════════════════════════════════════
   Auth — Login & Register
   ═══════════════════════════════════════════════════════════════ */

import { API }                    from "./api.js";
import { navigate, showToast, State } from "./app.js";
import { startDashboard }         from "./dashboard.js";
import { startQuiz }              from "./onboarding.js";

export function initAuth() {
  // ── Login ──────────────────────────────────────────────────────
  document.getElementById("btn-login").addEventListener("click", doLogin);
  document.getElementById("login-password").addEventListener("keydown", e => {
    if (e.key === "Enter") doLogin();
  });
  document.getElementById("link-to-register").addEventListener("click", () => {
    clearForm("screen-login");
    navigate("screen-register");
  });

  // Toggle password visibility
  setupPwToggle("login-password", "toggle-login-pw");
  setupPwToggle("register-password", "toggle-reg-pw");
  setupPwToggle("register-confirm", "toggle-reg-confirm");

  // ── Register ───────────────────────────────────────────────────
  document.getElementById("btn-register").addEventListener("click", doRegister);
  document.getElementById("register-confirm").addEventListener("keydown", e => {
    if (e.key === "Enter") doRegister();
  });
  document.getElementById("link-to-login").addEventListener("click", () => {
    clearForm("screen-register");
    navigate("screen-login");
  });
}

async function doLogin() {
  const username = val("login-username");
  const password = val("login-password");
  setError("login-error", "");

  if (!username || !password) {
    setError("login-error", "Please fill in all fields.");
    return;
  }

  setBtnLoading("btn-login", true);
  try {
    const res = await API.login(username, password);
    if (!res.ok) {
      setError("login-error", res.message);
      return;
    }
    State.user = { username: username.trim().toLowerCase(), ...res.user };
    showToast(`Welcome back, ${res.user.name}! 👋`);

    if (!res.user.onboarded) {
      startQuiz();
    } else {
      startDashboard();
    }
  } catch {
    setError("login-error", "Cannot connect to server. Is it running?");
  } finally {
    setBtnLoading("btn-login", false);
  }
}

async function doRegister() {
  const name     = val("register-name");
  const username = val("register-username");
  const password = val("register-password");
  const confirm  = val("register-confirm");
  setError("register-error", "");

  if (!name || !username || !password || !confirm) {
    setError("register-error", "All fields are required.");
    return;
  }
  if (password !== confirm) {
    setError("register-error", "Passwords do not match.");
    return;
  }
  if (password.length < 6) {
    setError("register-error", "Password must be at least 6 characters.");
    return;
  }

  setBtnLoading("btn-register", true);
  try {
    const res = await API.register(name, username, password);
    if (!res.ok) {
      setError("register-error", res.message);
      return;
    }
    // Auto-login
    const loginRes = await API.login(username, password);
    State.user = { username: username.trim().toLowerCase(), ...loginRes.user };
    showToast("Account created! Let's set you up 🎉");
    startQuiz();
  } catch {
    setError("register-error", "Cannot connect to server.");
  } finally {
    setBtnLoading("btn-register", false);
  }
}

// ── Helpers ───────────────────────────────────────────────────────
function val(id) { return document.getElementById(id).value.trim(); }

function setError(id, msg) {
  const el = document.getElementById(id);
  if (el) el.textContent = msg;
}

function setBtnLoading(id, loading) {
  const btn = document.getElementById(id);
  if (!btn) return;
  btn.disabled = loading;
  btn.innerHTML = loading
    ? `<span class="spinner"></span>`
    : btn.dataset.label || btn.textContent;
}

function clearForm(screenId) {
  document.querySelectorAll(`#${screenId} input`).forEach(i => i.value = "");
  document.querySelectorAll(`#${screenId} .error-msg`).forEach(e => e.textContent = "");
}

function setupPwToggle(inputId, btnId) {
  const btn = document.getElementById(btnId);
  const inp = document.getElementById(inputId);
  if (!btn || !inp) return;
  btn.addEventListener("click", () => {
    const show = inp.type === "password";
    inp.type = show ? "text" : "password";
    btn.textContent = show ? "🙈" : "👁️";
  });
}
