"""Web interface of the Multi-Vector Anti-Phishing Firewall (Project 18).

A small Flask application that wraps :class:`firewall.PhishingFirewall` and
shows the firewall working in real time.

Pages
-----
``GET /``             Analyze page: paste an email and see the full decision.
``GET /inbox``        Live inbox: the 40 demo emails arrive one by one and are
                      analyzed live, then sorted into Inbox / Quarantine / Blocked.
``GET /performance``  Model performance: architecture, results on split C and
                      report figures.

JSON API
--------
``POST /api/analyze``     ``{sender, subject, body}`` -> engine result.
``GET  /api/demo-inbox``  The 40 demo emails (without the stored scores).

Run with::

    .venv\\Scripts\\python.exe app.py

then open http://127.0.0.1:5000. The debug reloader is OFF on purpose: the
reloader starts the program twice, which would load the models twice.
"""

import csv
import json
import threading
import time
from pathlib import Path

from flask import Flask, abort, jsonify, render_template, request, send_from_directory

from firewall import PhishingFirewall

# ──────────────────────────────────────────────────────────────────────────────
# Paths and limits
# ──────────────────────────────────────────────────────────────────────────────
PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = PROJECT_ROOT / "data"
FIGURES_DIR = PROJECT_ROOT / "figures"

HOST, PORT = "127.0.0.1", 5000

MAX_BODY_CHARS = 20_000      # longer bodies are rejected (DistilBERT reads 512 tokens anyway)
MAX_SENDER_CHARS = 500
MAX_SUBJECT_CHARS = 1_000

# Results of the decision policy on split C (16,498 unseen emails), copied from
# the output of notebook 04 - shown on the Performance page.
SPLIT_C_SIZE = 16_498
POLICY_RESULTS_C = [
    {"value": "98.65%", "label": "Phishing blocked",                    "action": "block"},
    {"value": "0.20%",  "label": "Attacks delivered (17 emails)",       "action": "deliver"},
    {"value": "98.46%", "label": "Legitimate delivered",                "action": "deliver"},
    {"value": "0.21%",  "label": "Legitimate blocked (17 emails)",      "action": "block"},
    {"value": "1.24%",  "label": "Quarantine load (of all emails)",     "action": "quarantine"},
]

# Caption of every report figure, in display order (Performance page gallery).
FIGURE_CAPTIONS = [
    ("email_class_distribution.png",
     "Email dataset: overall class balance (39,595 legitimate / 42,891 phishing) and composition of the 6 sources."),
    ("email_body_length.png",
     "Email body length in words per class; the dashed line is the approximate DistilBERT limit of 512 tokens."),
    ("top_words.png",
     "Top 20 words in legitimate and phishing emails (Enron artifacts such as 'enron', 'ect', 'hou' are removed before training)."),
    ("urgency_terms.png",
     "Share of emails containing urgency / manipulation terms such as 'click', 'account', 'urgent'."),
    ("webpages_features.png",
     "Webpages dataset: share of malicious pages by HTTPS and WHOIS status, and URL length distribution."),
    ("nb_top_tokens.png",
     "Naive Bayes metadata model: the most legitimate- and phishing-oriented tokens it learned."),
    ("cm_naive_bayes_metadata.png",
     "Confusion matrix of the Naive Bayes metadata model on split C (threshold 0.5)."),
    ("body_token_length.png",
     "Body length in DistilBERT tokens; the red line marks the 512-token limit (longer bodies are truncated)."),
    ("cm_distilbert_body.png",
     "Confusion matrix of DistilBERT on the email body, split C (threshold 0.5)."),
    ("cm_url_model.png",
     "Confusion matrix of the URL model on the webpages test set (benign vs malicious URLs)."),
    ("cm_page_model_all_features.png",
     "Confusion matrix of an offline page model using all page features (comparison only, not used by the firewall)."),
    ("fusion_weights.png",
     "Weights learned by the fusion Logistic Regression: how much each vector pushes towards phishing."),
    ("fusion_vs_single_models.png",
     "ROC curves of the single models vs the fusion, and confusion matrix of the fused firewall on split C."),
    ("decision_policy.png",
     "Fused probability on split C (log scale) with the two decision thresholds t_low and t_high."),
]

# ──────────────────────────────────────────────────────────────────────────────
# Start-up: load the models and the demo data ONCE
# ──────────────────────────────────────────────────────────────────────────────
print("Loading the firewall models (this takes a few seconds)...")
FIREWALL = PhishingFirewall()
# The Flask development server answers requests in several threads; the lock
# makes sure only one email is analyzed at a time by the shared models.
ANALYZE_LOCK = threading.Lock()

POLICY = {"t_low": FIREWALL.t_low, "t_high": FIREWALL.t_high}


def load_demo_inbox():
    """Read data/demo_inbox.json and keep only the fields the browser needs.

    The scores stored in the file are deliberately NOT sent: the live inbox
    must recompute everything through ``/api/analyze``. The export wrote
    ``"(no subject)"`` for missing subjects; training used an empty subject,
    so it is converted back to ``""`` here.
    """
    with open(DATA_DIR / "demo_inbox.json", encoding="utf-8") as f:
        emails = json.load(f)
    return [
        {
            "id": e["email_id"],
            "source": e["source"],
            "true_label": e["true_label"],
            "sender": e["sender"],
            "subject": "" if e["subject"] == "(no subject)" else e["subject"],
            "body": e["body"],
        }
        for e in emails
    ]


def load_model_comparison():
    """Read data/model_comparison_C.csv and format every metric as a percentage."""
    rows = []
    with open(DATA_DIR / "model_comparison_C.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            rows.append({
                "model": row["model"],
                "metrics": [f"{float(row[m]) * 100:.2f}%"
                            for m in ["accuracy", "precision", "recall", "F1", "ROC-AUC", "PR-AUC"]],
                "errors": f"{int(row['errors']):,}",
                "is_fusion": "fusion" in row["model"].lower(),
            })
    return rows


DEMO_INBOX = load_demo_inbox()
MODEL_COMPARISON = load_model_comparison()

app = Flask(__name__)
app.json.sort_keys = False      # keep the engine's key order in JSON responses


@app.context_processor
def inject_policy():
    """Make the thresholds available to every template (used by the JavaScript)."""
    return {"policy": POLICY}


# ──────────────────────────────────────────────────────────────────────────────
# Pages
# ──────────────────────────────────────────────────────────────────────────────
@app.get("/")
def analyze_page():
    """Analyze page: form + detailed result panel."""
    return render_template("analyze.html", active="analyze")


@app.get("/inbox")
def inbox_page():
    """Live inbox simulation page."""
    return render_template("inbox.html", active="inbox")


@app.get("/performance")
def performance_page():
    """Model performance page: architecture, comparison table, policy, figures."""
    figures = [{"file": name, "caption": caption}
               for name, caption in FIGURE_CAPTIONS if (FIGURES_DIR / name).is_file()]
    return render_template("performance.html", active="performance",
                           comparison=MODEL_COMPARISON, policy_results=POLICY_RESULTS_C,
                           split_size=SPLIT_C_SIZE, figures=figures)


@app.get("/figures/<path:filename>")
def figure_file(filename):
    """Serve a report figure from figures/ (read-only, PNG files only)."""
    if not filename.lower().endswith(".png"):
        abort(404)
    return send_from_directory(FIGURES_DIR, filename)   # refuses paths outside figures/


# ──────────────────────────────────────────────────────────────────────────────
# JSON API
# ──────────────────────────────────────────────────────────────────────────────
def json_error(message, status=400):
    """Return ``{"error": message}`` with the given HTTP status."""
    return jsonify({"error": message}), status


@app.post("/api/analyze")
def api_analyze():
    """Analyze one email sent as JSON ``{sender, subject, body}``.

    ``body`` is required; ``sender`` and ``subject`` may be empty. The response
    is the engine result plus ``elapsed_ms`` (model time on the server) and the
    policy thresholds ``t_low`` / ``t_high``.
    """
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return json_error("Send a JSON object: {\"sender\": ..., \"subject\": ..., \"body\": ...}.")

    sender = data.get("sender") or ""
    subject = data.get("subject") or ""
    body = data.get("body")

    # ── Validation ──
    for name, value in (("sender", sender), ("subject", subject)):
        if not isinstance(value, str):
            return json_error(f"'{name}' must be a string.")
    if not isinstance(body, str) or not body.strip():
        return json_error("'body' is required and must be a non-empty string.")
    if len(body) > MAX_BODY_CHARS:
        return json_error(f"'body' is too long ({len(body):,} characters, maximum {MAX_BODY_CHARS:,}).", 413)
    if len(sender) > MAX_SENDER_CHARS:
        return json_error(f"'sender' is too long (maximum {MAX_SENDER_CHARS} characters).")
    if len(subject) > MAX_SUBJECT_CHARS:
        return json_error(f"'subject' is too long (maximum {MAX_SUBJECT_CHARS:,} characters).")

    # ── Analysis ──
    with ANALYZE_LOCK:
        start = time.perf_counter()
        result = FIREWALL.analyze(sender, subject, body)
        elapsed_ms = (time.perf_counter() - start) * 1000

    result["elapsed_ms"] = round(elapsed_ms, 1)
    result.update(POLICY)
    return jsonify(result)


@app.get("/api/demo-inbox")
def api_demo_inbox():
    """Return the 40 demo emails (id, source, true_label, sender, subject, body)."""
    return jsonify(DEMO_INBOX)


@app.errorhandler(404)
def not_found(error):
    """JSON error for API calls, plain message otherwise."""
    if request.path.startswith("/api/"):
        return json_error("Unknown API endpoint.", 404)
    return "Page not found.", 404


@app.errorhandler(405)
def method_not_allowed(error):
    """JSON error when an API endpoint is called with the wrong HTTP method."""
    if request.path.startswith("/api/"):
        return json_error(f"Method {request.method} is not allowed here.", 405)
    return "Method not allowed.", 405


if __name__ == "__main__":
    print(f"\n  Firewall ready. Open  http://{HOST}:{PORT}  in your browser.\n"
          "  Press CTRL+C to stop the server.\n")
    app.run(host=HOST, port=PORT, debug=False, use_reloader=False)
