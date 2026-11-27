/*
 * common.js - helpers shared by the Analyze page and the Live inbox page.
 *
 * - calling the JSON API (/api/analyze, /api/demo-inbox)
 * - formatting probabilities
 * - building the detailed result panel (verdict, 3 vectors, policy scale,
 *   reasons, links, timing), reused in the inbox detail modal.
 *
 * All text coming from emails is escaped before being inserted in the page,
 * so a malicious email cannot inject HTML or scripts into the demo.
 */

"use strict";

/**
 * Decision thresholds (from models/policy.json), written by the server as
 * data-t-low / data-t-high attributes on <body> in templates/base.html.
 */
window.POLICY = {
  t_low: parseFloat(document.body.dataset.tLow),
  t_high: parseFloat(document.body.dataset.tHigh),
};

/** CSS class used for each action (same colors everywhere). */
const ACTION_CLASS = { Deliver: "deliver", Quarantine: "quarantine", Block: "block" };

/** Escape a string so it can be safely inserted into HTML. */
function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

/** Format a probability (0-1) as a percentage, without misleading "0%" / "100%". */
function formatPct(p, digits = 2) {
  const value = p * 100;
  const smallest = Math.pow(10, -digits);
  if (value > 0 && value < smallest) return `<${smallest.toFixed(digits)}%`;
  if (value < 100 && value > 100 - smallest) return `>${(100 - smallest).toFixed(digits)}%`;
  return `${value.toFixed(digits)}%`;
}

/** Risk level of a single detector score, used to color its bar. */
function riskClass(p) {
  if (p >= 0.7) return "risk-high";
  if (p >= 0.3) return "risk-mid";
  return "risk-low";
}

/**
 * Compare the firewall action with the true label.
 * Returns "ok" (correct), "bad" (error) or "hold" (legitimate email quarantined:
 * held for human review, not counted as an error).
 */
function judge(action, trueLabel) {
  const phishing = trueLabel === "Phishing";
  if (phishing) return action === "Deliver" ? "bad" : "ok";
  if (action === "Deliver") return "ok";
  return action === "Quarantine" ? "hold" : "bad";
}

const JUDGE_MARK = { ok: "✓", bad: "✗", hold: "⏸" };
const JUDGE_TEXT = { ok: "Correct decision", bad: "Wrong decision", hold: "Legitimate email held for review" };

/* ── API calls ─────────────────────────────────────────────────────────── */

let demoInboxPromise = null;

/** Load the 40 demo emails once and cache them. */
function fetchDemoInbox() {
  if (!demoInboxPromise) {
    demoInboxPromise = fetch("/api/demo-inbox").then((res) => {
      if (!res.ok) throw new Error("Could not load the demo inbox.");
      return res.json();
    });
  }
  return demoInboxPromise;
}

/** Send one email to the firewall. Throws an Error with the server message on failure. */
async function analyzeEmail({ sender, subject, body }) {
  let res;
  try {
    res = await fetch("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ sender, subject, body }),
    });
  } catch (err) {
    throw new Error("The server is not reachable. Is app.py still running?");
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || `Server error (HTTP ${res.status}).`);
  return data;
}

/* ── Result panel ──────────────────────────────────────────────────────── */

/** One horizontal score bar for a detector. */
function vectorBar(label, model, score, available = true) {
  if (!available) {
    return `
      <div class="vector">
        <div class="vector-head"><span>${label} <span class="muted">(${model})</span></span>
          <span class="muted">no links</span></div>
        <div class="bar"><div class="bar-fill disabled" style="width:100%"></div></div>
      </div>`;
  }
  return `
    <div class="vector">
      <div class="vector-head"><span>${label} <span class="muted">(${model})</span></span>
        <strong>${formatPct(score, 1)}</strong></div>
      <div class="bar"><div class="bar-fill ${riskClass(score)}" style="width:${(score * 100).toFixed(1)}%"></div></div>
    </div>`;
}

/** 0-100% scale with the three policy zones and the fused score marked on it. */
function policyScale(score, tLow, tHigh) {
  const low = tLow * 100, high = tHigh * 100, s = Math.min(100, Math.max(0, score * 100));
  return `
    <div class="scale">
      <div class="scale-zone deliver" style="width:${low}%"></div>
      <div class="scale-zone quarantine" style="width:${high - low}%"></div>
      <div class="scale-zone block" style="width:${100 - high}%"></div>
      <div class="scale-marker" style="left:${s}%"></div>
    </div>
    <!-- t_low label starts at its tick, t_high label ends at its tick (never overflows) -->
    <div class="scale-ticks">
      <span class="tick-low" style="left:${low}%">▲ t_low ${low.toFixed(0)}%</span>
      <span class="tick-high" style="left:${high}%">t_high ${high.toFixed(0)}% ▲</span>
    </div>
    <div class="scale-ends muted small"><span>0%</span><span>100%</span></div>
    <p class="muted small">Below t_low the email is delivered, from t_high it is blocked,
      in between it is quarantined for review. The black marker is this email's fused score.</p>`;
}

/**
 * Build the full result panel HTML from an /api/analyze response.
 * options.trueLabel (optional) adds the true label and the correctness marker.
 */
function renderResult(r, options = {}) {
  const cls = ACTION_CLASS[r.action];
  const tLow = r.t_low ?? window.POLICY.t_low;
  const tHigh = r.t_high ?? window.POLICY.t_high;

  let truth = "";
  if (options.trueLabel) {
    const j = judge(r.action, options.trueLabel);
    truth = `<div class="truth">True label: <strong>${escapeHtml(options.trueLabel)}</strong>
      <span class="marker ${j}">${JUDGE_MARK[j]}</span> <span class="muted">${JUDGE_TEXT[j]}</span></div>`;
  }

  const urls = r.urls.length
    ? `<ul class="url-list">${r.urls.map((u) => `
        <li><span class="url-text" title="${escapeHtml(u.url)}">${escapeHtml(u.url)}</span>
          <span class="url-score ${riskClass(u.score)}">${formatPct(u.score, 1)}</span></li>`).join("")}</ul>`
    : `<p class="muted">No links found in the body.</p>`;

  return `
    <div class="verdict ${cls}">
      <div class="verdict-action">${r.action.toUpperCase()}</div>
      <div class="verdict-score">Fused phishing probability <strong>${formatPct(r.fusion_score)}</strong></div>
    </div>
    ${truth}

    <h3>Detectors</h3>
    ${vectorBar("Headers &amp; metadata", "Naive Bayes", r.nb_score)}
    ${vectorBar("Body language", "DistilBERT", r.bert_score)}
    ${vectorBar("Links", "URL model", r.url_score, r.has_url === 1)}

    <h3>Decision policy</h3>
    ${policyScale(r.fusion_score, tLow, tHigh)}

    <h3>Why?</h3>
    <ul class="reasons">${r.reasons.map((x) => `<li>${escapeHtml(x)}</li>`).join("")}</ul>

    <h3>Links found (${r.url_count})</h3>
    ${urls}

    <p class="timing muted small">Analysis time: <strong>${r.elapsed_ms.toFixed(0)} ms</strong> (server, CPU)</p>`;
}
