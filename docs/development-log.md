# Development log

History of the project by phase, in chronological order. Each phase lists its goal, the main technical decisions and the measured result.

> **Development note.** AI assistants were used during the project as a support tool (help with code, debugging and documentation drafting). The author directed every phase, chose and validated the design, ran all experiments (Kaggle and local), and reviewed and tested every component. Every number reported here comes from saved notebook outputs or test runs.

| Phase | Environment | Date |
|---|---|---|
| 0. Planning and architecture | Project brief analysis | before 2026-11-23 |
| 1. EDA (notebook 01) | Kaggle notebook | before 2026-11-23 |
| 2. Preprocessing, Naive Bayes, URL model (notebook 02) | Kaggle notebook | before 2026-11-23 |
| 3. DistilBERT (notebook 03) | Kaggle notebook (T4 GPU) | before 2026-11-23 |
| 4. Fusion and decision policy (notebook 04) | Kaggle notebook | before 2026-11-23 |
| 5. Prediction engine and parity test | Local (Windows, Python 3.13) | 2026-11-23 |
| 6. Web interface | Local (Flask) | 2026-11-23 – 2026-11-24 |
| 7. Documentation, organization and publication | Local + Git / GitHub | 2026-11-24 onward |

---

## 0. Planning and architecture

- Analysis of the project brief (Project 18: multi-vector anti-phishing firewall: Naive Bayes on headers/metadata, Transformer on the body, Logistic Regression for automatic quarantine).
- Architecture: 3 independent vectors → Logistic Regression fusion → Deliver / Quarantine / Block.
- Blending protocol: split A 60% (train base models) / B 20% (train fusion + choose thresholds) / C 20% (final untouched test).
- DistilBERT chosen for real-time speed.
- Training on Kaggle (free T4 GPU).

## 1. EDA (notebook 01)

- The 6 email sources total 82,486 emails, exactly the combined file → the 6 sources are used (they keep the sender/date headers).
- Header metadata exists only in 4 sources; the `urls` column is a 0/1 flag → real links are extracted from the bodies (159,563 links, 95.3% agreement with the flag).
- No duplicate emails.
- Nazario and Nigerian_Fraud are 100% phishing → source-bias risk.
- Corpus artifacts found (`enron`, `ect`, `hou`, mailing-list words).
- Urgency words are more frequent in phishing but weak alone → motivates a Transformer.
- Webpages dataset: 1.56M pages, ≈2.3% malicious; `js_obf_len`, `https` and `who_is` separate almost perfectly but need page visits → URL-text-only model for real time.

## 2. Preprocessing, Naive Bayes and URL model (notebook 02)

- Cleaning (links → `urltoken`, addresses → `emailtoken`, Enron artifacts removed), metadata document (subject + sender domain/TLD/presence + link-count tokens; date excluded to avoid source leakage), A/B/C split stratified by source + label.
- Naive Bayes alpha tuned by cross-validation: an unshuffled CV (rows ordered by source) gave an unfairly low F1 of 0.899 → fixed with shuffled stratified folds (CV F1 0.947, test F1 0.955).
- URL model: Complement Naive Bayes on hashed character 3–5-grams (ROC-AUC 0.943, PR-AUC 0.634 vs a 0.022 random baseline).
- Offline Model B with all page features (ROC-AUC 0.999) to measure the cost of real time.

## 3. DistilBERT (notebook 03)

- DistilBERT fine-tuned 2 epochs on split A (validation F1 0.9835 → 0.9903).
- Hugging Face token stored in Kaggle Secrets.
- A 30-step DRY_RUN mode tested the pipeline before the full GPU run.
- Two failed background runs were debugged: a cell run without its imports, and an edit that merged two lines so that `EPOCHS = 2` ended up inside a comment.
- Result on C: F1 0.993, 114 errors.

## 4. Fusion and decision policy (notebook 04)

- Fusion features = log-odds of the 3 scores + has_url; learned weights DistilBERT +4.76, Naive Bayes +2.67, URL +0.13, has_url −0.18.
- Fusion on C: 90 errors (vs 114 DistilBERT alone, 765 Naive Bayes alone).
- Thresholds chosen on B with out-of-fold scores: t_low = 0.12, t_high = 0.92 → 98.65% of phishing blocked, 17 attacks delivered (0.20%), 17 legitimate blocked (0.21%), quarantine load 1.24%.
- Error analysis: missed attacks are mostly polite commercial spam; several "legitimate blocked" emails look like mislabeled spam (label noise).
- A demo inbox of 40 unseen emails exported for the web app.

---

## 5. Prediction engine and parity test

**Goal:** run the trained models locally on Windows, in one reusable engine, and prove that it reproduces the Kaggle scores.

**Work done:**
- Python environment: Python 3.13.17 installed next to the system Python (PATH unchanged) and `.venv` created with it. Library versions match Kaggle (scikit-learn 1.6.1, transformers 5.20.2, torch 2.11.0+cpu) and are pinned in `requirements.txt`.
- `firewall/engine.py` (`PhishingFirewall.analyze`) and `firewall/__init__.py`, with the preprocessing copied unchanged from the notebooks.
- `tests/check_parity.py`: compares the local scores with the Kaggle scores on the 40 demo emails.

**Result:**
- **40/40 matching actions.** Maximum differences: nb_score 5e-11, url_score 4e-11, bert_score 3.4e-4 (GPU FP16 vs CPU FP32), fusion_score 6.3e-4.
- About 285 ms per email on CPU.
- Note: notebook 04 cut the demo-inbox bodies to 5,000 characters, which explains the small remaining differences.

## 6. Web interface

**Goal:** a Flask web application that shows the firewall working in real time, for the demonstration.

**Work done:**
- `app.py` (models loaded once at startup, debug reloader off, a lock protecting the shared models).
- 3 pages: **Analyze** (`/`, analyze any email), **Live inbox** (`/inbox`, real-time simulation of 40 unseen emails), **Performance** (`/performance`, results, figures and architecture).
- JSON API: `/api/analyze` and `/api/demo-inbox`, with input validation (missing/empty body → 400, body over 20,000 characters → 413, non-JSON → 400).
- Plain HTML/CSS/JavaScript in `templates/` and `static/`, no build step.

**Result:**
- All pages and static files return HTTP 200; `/api/demo-inbox` returns 40 emails.
- A headless browser ran the full 40-email simulation with no JavaScript error. Final counts: 17 delivered / 6 quarantined / 17 blocked, matching the Kaggle actions.

**Fixes and polish after browser review:**
- Pause no longer lets the email being analyzed land in a folder; favicon 404 fixed.
- Thresholds passed to JavaScript through `data-t-low` / `data-t-high` attributes on `<body>` (removes false editor warnings from a Jinja placeholder inside `<script>`).
- Figures load immediately (lazy loading removed); all 14 figures verified at every tested width.
- Responsive layout: results table fits from 800 px, two-column Analyze page from 1100 px, inbox folders side by side from 900 px with independent scrolling; redrawn architecture diagram; equal policy cards; figure lightbox.
- Tested at 1366, 1920, 800 and 390 px.

## 7. Documentation, organization and publication

**Goal:** document the project, organize the folder and publish the repository.

**Work done:**
- Documentation: `README.md`, `models/README.md`, `data/README.md`, `docs/architecture.md`, `docs/project-structure.md`, `docs/how-to-run.md` and this log.
- Notebook 03: a conclusions cell added at the end, with numbers read only from the saved outputs (confusion matrix 7,869 / 51 / 63 / 8,515, cross-checked with the classification report); existing cells and outputs unchanged; `nbformat` validation passed.
- Folder organization (nothing deleted): course PDF and unique Kaggle files (parquet files, original notebook 03, safety copy of the models) moved to a private workspace folder; duplicates, zips and old screenshots archived (duplicates confirmed by file hash). No code file moved, so no path changed.
- Secret scan: nothing found (the Hugging Face token is read from Kaggle Secrets and never written in a file).
- `.gitignore`: virtual environment, caches, editor files and the 255 MB `model.safetensors` (above GitHub's 100 MB limit).
- Git: commits in logical parts with their real dates; the DistilBERT weights are published as an asset of GitHub release v1.0 (link in `models/README.md`).

**Result:**
- After the reorganization: parity test 40/40 matching actions (fusion_score max difference 6.3e-4); every page, static file and API route returns the expected HTTP status; all 14 figures load with no JavaScript error; no code file modified; no secret found.
