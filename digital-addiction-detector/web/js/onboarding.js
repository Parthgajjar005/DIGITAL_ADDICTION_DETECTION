/* ═══════════════════════════════════════════════════════════════
   Onboarding — Habit Quiz + Results
   ═══════════════════════════════════════════════════════════════ */

import { API }                         from "./api.js";
import { navigate, showToast, State, fmtHM } from "./app.js";
import { startDashboard }              from "./dashboard.js";

let _questions = [];
let _answers   = [];
let _step      = 0;
let _profile   = null;

export function initOnboarding() {
  document.getElementById("btn-quiz-next").addEventListener("click", quizNext);
  document.getElementById("btn-quiz-back").addEventListener("click", quizBack);
  document.getElementById("btn-start-journey").addEventListener("click", finishOnboarding);
}

export async function startQuiz() {
  try {
    _questions = await API.questions();
  } catch {
    showToast("Could not load quiz. Using defaults.");
    _questions = [];
  }
  _answers = new Array(_questions.length).fill(-1);
  _step    = 0;
  navigate("screen-onboarding");
  renderQuestion();
}

function renderQuestion() {
  const q     = _questions[_step];
  const total = _questions.length;

  // Progress
  document.getElementById("quiz-step-text").textContent = `Question ${_step + 1} of ${total}`;
  const pct = Math.round((_step + 1) / total * 100);
  document.getElementById("quiz-progress-fill").style.width = pct + "%";

  // Question
  document.getElementById("quiz-emoji").textContent    = q.emoji;
  document.getElementById("quiz-question").textContent = q.text;

  // Options
  const box = document.getElementById("quiz-options");
  box.innerHTML = "";
  q.options.forEach((opt, i) => {
    const btn = document.createElement("button");
    btn.className = "option-btn" + (_answers[_step] === i ? " selected" : "");
    btn.innerHTML = `
      <span class="opt-check">${_answers[_step] === i ? "✓" : ""}</span>
      <span>${opt}</span>`;
    btn.addEventListener("click", () => selectOption(i));
    box.appendChild(btn);
  });

  // Nav buttons
  document.getElementById("btn-quiz-back").disabled = (_step === 0);
  const nextBtn = document.getElementById("btn-quiz-next");
  nextBtn.disabled = (_answers[_step] === -1);
  nextBtn.textContent = (_step === total - 1) ? "See My Results 🎯" : "Next →";
}

function selectOption(index) {
  _answers[_step] = index;
  // Update UI
  document.querySelectorAll(".option-btn").forEach((btn, i) => {
    const selected = i === index;
    btn.classList.toggle("selected", selected);
    btn.querySelector(".opt-check").textContent = selected ? "✓" : "";
  });
  document.getElementById("btn-quiz-next").disabled = false;
}

function quizNext() {
  if (_answers[_step] === -1) return;
  if (_step < _questions.length - 1) {
    _step++;
    renderQuestion();
  } else {
    submitQuiz();
  }
}

function quizBack() {
  if (_step > 0) { _step--; renderQuestion(); }
}

async function submitQuiz() {
  const btn = document.getElementById("btn-quiz-next");
  btn.disabled = true;
  btn.innerHTML = `<span class="spinner"></span>`;

  try {
    const res = await API.completeOnboarding(State.user.username, _answers);
    _profile = res.profile;
    State.user.profile   = _profile;
    State.user.onboarded = true;
    showResult(_profile);
  } catch {
    showToast("Error saving results. Please try again.");
    btn.disabled = false;
    btn.textContent = "See My Results 🎯";
  }
}

function showResult(p) {
  const colorMap = {
    Low:      "var(--safe)",
    Moderate: "var(--warn)",
    High:     "#ff7043",
    Critical: "var(--danger)",
  };
  const color = colorMap[p.risk] || "var(--accent)";

  document.getElementById("result-risk-label").textContent  = p.risk;
  document.getElementById("result-risk-label").style.color  = color;
  document.getElementById("result-message").textContent     = p.message;
  document.getElementById("result-score").textContent       = `Score: ${p.score} / ${p.max_score}`;
  document.getElementById("result-warn-limit").textContent  = `${p.warning_hours}h`;
  document.getElementById("result-danger-limit").textContent= `${p.danger_hours}h`;

  // Risk meter needle
  const pct = p.score / p.max_score * 100;
  setTimeout(() => {
    document.getElementById("risk-needle").style.left = pct + "%";
  }, 300);

  // Risk bar fill
  const fill = document.getElementById("result-risk-fill");
  fill.style.width = pct + "%";
  fill.className   = "progress-fill" + (pct > 75 ? " danger" : pct > 50 ? " warn" : "");

  navigate("screen-result");
}

async function finishOnboarding() {
  startDashboard();
}
