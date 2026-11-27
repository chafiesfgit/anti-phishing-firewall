/*
 * inbox.js - real-time inbox simulation (/inbox).
 *
 * The 40 demo emails "arrive" one by one. Each email is sent LIVE to
 * /api/analyze, then a card is placed in the folder chosen by the firewall
 * (Inbox / Quarantine / Blocked). Start, Pause and Reset control the run;
 * the speed selector sets the time spent per email.
 */

"use strict";

const ACTIONS = ["Deliver", "Quarantine", "Block"];

const startBtn = document.getElementById("start-btn");
const pauseBtn = document.getElementById("pause-btn");
const resetBtn = document.getElementById("reset-btn");
const speedSelect = document.getElementById("speed");
const progressFill = document.getElementById("progress-fill");
const progressText = document.getElementById("progress-text");
const incoming = document.getElementById("incoming");
const errorBox = document.getElementById("inbox-error");
const summary = document.getElementById("summary");
const modal = document.getElementById("modal");

/* ── Simulation state ──────────────────────────────────────────────────── */
const state = {
  emails: [],        // the 40 demo emails
  next: 0,           // index of the next email to analyze
  results: [],       // {email, result} for every analyzed email
  running: false,    // a run loop is active
  paused: false,
  runId: 0,          // incremented on Reset so an old loop stops by itself
};

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

/** Wait while the simulation is paused (returns early if the run was reset). */
async function waitWhilePaused(runId) {
  while (state.paused && runId === state.runId) await sleep(100);
}

/* ── Rendering ─────────────────────────────────────────────────────────── */

function updateProgress() {
  const total = state.emails.length || 40;
  progressFill.style.width = `${(state.next / total) * 100}%`;
  progressText.textContent = `${state.next} / ${total} emails`;
}

function updateCounters() {
  for (const action of ACTIONS) {
    const n = state.results.filter((x) => x.result.action === action).length;
    document.getElementById(`count-${action}`).textContent = n;
  }
}

/** Create the card of an analyzed email and put it at the top of its folder. */
function addCard(index) {
  const { email, result } = state.results[index];
  const verdict = judge(result.action, email.true_label);
  const card = document.createElement("button");
  card.type = "button";
  card.className = `mail-card ${ACTION_CLASS[result.action]} appear`;
  card.innerHTML = `
    <div class="mail-top">
      <span class="mail-sender">${escapeHtml(email.sender || "(unknown sender)")}</span>
      <span class="marker ${verdict}" title="${JUDGE_TEXT[verdict]}">${JUDGE_MARK[verdict]}</span>
    </div>
    <div class="mail-subject">${escapeHtml(email.subject || "(no subject)")}</div>
    <div class="mail-score">Fused score <strong>${formatPct(result.fusion_score)}</strong></div>`;
  card.addEventListener("click", () => openModal(index));
  document.getElementById(`list-${result.action}`).prepend(card);
}

/** Summary bar shown when all emails have been processed. */
function showSummary() {
  const r = state.results;
  const count = (label, action) =>
    r.filter((x) => x.email.true_label === label && x.result.action === action).length;
  const phishing = r.filter((x) => x.email.true_label === "Phishing").length;
  const legit = r.length - phishing;
  const avgMs = r.reduce((sum, x) => sum + x.result.elapsed_ms, 0) / r.length;

  // Each tile takes the color of the action it counts (same as the Performance page).
  const stats = [
    ["block", `${count("Phishing", "Block")} / ${phishing}`, "Phishing blocked"],
    ["deliver", `${count("Phishing", "Deliver")}`, "Attacks delivered"],
    ["deliver", `${count("Legitimate", "Deliver")} / ${legit}`, "Legitimate delivered"],
    ["block", `${count("Legitimate", "Block")}`, "Legitimate blocked"],
    ["quarantine", `${r.filter((x) => x.result.action === "Quarantine").length}`, "Quarantined"],
    ["neutral", `${avgMs.toFixed(0)} ms`, "Average analysis time"],
  ];
  document.getElementById("summary-grid").innerHTML = stats.map(([cls, value, label]) => `
    <div class="stat ${cls}"><div class="stat-value">${value}</div><div class="stat-label">${label}</div></div>`).join("");
  summary.hidden = false;
  summary.scrollIntoView({ behavior: "smooth", block: "nearest" });   // bring the summary into view
}

/* ── Detail modal ──────────────────────────────────────────────────────── */

function openModal(index) {
  const { email, result } = state.results[index];
  document.getElementById("modal-title").textContent = email.subject || "(no subject)";
  document.getElementById("modal-content").innerHTML = `
    <p class="muted small">From: ${escapeHtml(email.sender || "(unknown sender)")} · Source: ${escapeHtml(email.source)} · Demo email #${email.id}</p>
    ${renderResult(result, { trueLabel: email.true_label })}
    <details class="email-body"><summary>Show the email body</summary><pre>${escapeHtml(email.body)}</pre></details>`;
  modal.hidden = false;
  document.getElementById("modal-close").focus();
}

function closeModal() {
  modal.hidden = true;
}

/* ── Main loop ─────────────────────────────────────────────────────────── */

async function run() {
  const runId = state.runId;
  state.running = true;

  while (state.next < state.emails.length) {
    await waitWhilePaused(runId);
    if (runId !== state.runId) return;           // Reset was pressed

    const email = state.emails[state.next];
    document.getElementById("incoming-subject").textContent = email.subject || "(no subject)";
    document.getElementById("incoming-sender").textContent = email.sender ? `from ${email.sender}` : "";
    incoming.hidden = false;

    const started = performance.now();
    let result;
    try {
      result = await analyzeEmail(email);        // LIVE call, no stored scores
    } catch (err) {
      errorBox.textContent = `${err.message} The simulation is paused.`;
      errorBox.hidden = false;
      state.paused = true;
      pauseBtn.textContent = "Resume";
      incoming.hidden = true;
      continue;                                   // retry the same email after Resume
    }
    // Keep the "analyzing..." state visible for the chosen time per email.
    const delay = Number(speedSelect.value);
    await sleep(Math.max(0, delay - (performance.now() - started)));
    // If Pause was pressed during the analysis, hold this email until Resume.
    await waitWhilePaused(runId);
    if (runId !== state.runId) return;

    errorBox.hidden = true;
    state.results.push({ email, result });
    addCard(state.results.length - 1);
    state.next += 1;
    updateCounters();
    updateProgress();
  }

  incoming.hidden = true;
  state.running = false;
  startBtn.disabled = true;
  pauseBtn.disabled = true;
  startBtn.textContent = "Finished";
  showSummary();
}

/* ── Controls ──────────────────────────────────────────────────────────── */

async function start() {
  errorBox.hidden = true;
  try {
    if (!state.emails.length) state.emails = await fetchDemoInbox();
  } catch (err) {
    errorBox.textContent = err.message;
    errorBox.hidden = false;
    return;
  }
  startBtn.disabled = true;
  startBtn.textContent = "Running...";
  pauseBtn.disabled = false;
  run();
}

function togglePause() {
  state.paused = !state.paused;
  pauseBtn.textContent = state.paused ? "Resume" : "Pause";
  if (!state.paused) errorBox.hidden = true;
}

function reset() {
  state.runId += 1;                                // stops the current loop
  Object.assign(state, { next: 0, results: [], running: false, paused: false });
  for (const action of ACTIONS) document.getElementById(`list-${action}`).innerHTML = "";
  updateCounters();
  updateProgress();
  incoming.hidden = true;
  summary.hidden = true;
  errorBox.hidden = true;
  startBtn.disabled = false;
  startBtn.textContent = "Start simulation";
  pauseBtn.disabled = true;
  pauseBtn.textContent = "Pause";
}

startBtn.addEventListener("click", start);
pauseBtn.addEventListener("click", togglePause);
resetBtn.addEventListener("click", reset);
document.getElementById("modal-close").addEventListener("click", closeModal);
modal.addEventListener("click", (e) => { if (e.target === modal) closeModal(); });   // click outside the box
document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeModal(); });
updateProgress();
