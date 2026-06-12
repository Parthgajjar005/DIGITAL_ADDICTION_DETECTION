/* API layer — all calls to Flask backend */

const BASE = "http://localhost:5000/api";

async function _post(path, body) {
  const r = await fetch(BASE + path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  return r.json();
}

async function _get(path) {
  const r = await fetch(BASE + path);
  return r.json();
}

export const API = {
  register: (name, username, password) =>
    _post("/register", { name, username, password }),

  login: (username, password) =>
    _post("/login", { username, password }),

  logout: (username) =>
    _post("/logout", { username }),

  questions: () => _get("/questions"),

  completeOnboarding: (username, answers) =>
    _post("/onboarding/complete", { username, answers }),

  status: (username) =>
    _get(`/status?user=${encodeURIComponent(username)}`),

  history: (username) =>
    _get(`/history?user=${encodeURIComponent(username)}`),

  startBreak: (username) =>
    _post("/break", { username, action: "stop" }),

  endBreak: (username) =>
    _post("/break", { username, action: "start" }),

  saveSettings: (username, warning_hours, danger_hours) =>
    _post("/settings", { username, warning_hours, danger_hours }),
};
