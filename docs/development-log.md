# Development log

History of the project by phase, in chronological order.

- **Sections 0–4** (planning and the four Kaggle notebooks) were done in a separate supervision chat. They are a **summary of a separate supervision chat (not verbatim prompts)**.
- **Sections 5–7** were done with Claude Code. Each section gives the goal, the prompts sent (verbatim content, shown in collapsible blocks) and the result.

| Phase | Where | Date |
|---|---|---|
| 0. Planning | Supervision chat | before 2026-11-23 |
| 1. EDA (notebook 01) | Supervision chat + Kaggle | before 2026-11-23 |
| 2. Preprocessing, Naive Bayes, URL model (notebook 02) | Supervision chat + Kaggle | before 2026-11-23 |
| 3. DistilBERT (notebook 03) | Supervision chat + Kaggle (T4 GPU) | before 2026-11-23 |
| 4. Fusion and decision policy (notebook 04) | Supervision chat + Kaggle | before 2026-11-23 |
| 5. Prediction engine and parity test | Claude Code | 2026-11-23 |
| 6. Web interface | Claude Code | 2026-11-23 – 2026-11-24 |
| 7. Documentation and organization | Claude Code | 2026-11-24 – 2026-11-25 |

---

## 0. Planning

*Summary of a separate supervision chat (not verbatim prompts).*

- Analysis of the project brief (Project 18: multi-vector anti-phishing firewall: Naive Bayes on headers/metadata, Transformer on the body, Logistic Regression for automatic quarantine).
- Architecture decided: 3 independent vectors → Logistic Regression fusion → Deliver / Quarantine / Block.
- Blending protocol: split A 60% (train base models) / B 20% (train fusion + choose thresholds) / C 20% (final untouched test).
- DistilBERT chosen for real-time speed.
- Training on Kaggle (free T4 GPU).

## 1. EDA (notebook 01)

*Summary of a separate supervision chat (not verbatim prompts).*

- The 6 email sources total 82,486 emails, exactly the combined file → the 6 sources are used (they keep the sender/date headers).
- Header metadata exists only in 4 sources; the `urls` column is a 0/1 flag → real links are extracted from the bodies (159,563 links, 95.3% agreement with the flag).
- No duplicate emails.
- Nazario and Nigerian_Fraud are 100% phishing → source-bias risk.
- Corpus artifacts found (`enron`, `ect`, `hou`, mailing-list words).
- Urgency words are more frequent in phishing but weak alone → motivates a Transformer.
- Webpages dataset: 1.56M pages, ≈2.3% malicious; `js_obf_len`, `https` and `who_is` separate almost perfectly but need page visits → URL-text-only model for real time.

## 2. Preprocessing, Naive Bayes and URL model (notebook 02)

*Summary of a separate supervision chat (not verbatim prompts).*

- Cleaning (links → `urltoken`, addresses → `emailtoken`, Enron artifacts removed), metadata document (subject + sender domain/TLD/presence + link-count tokens; date excluded to avoid source leakage), A/B/C split stratified by source + label.
- Naive Bayes alpha tuned by cross-validation: an unshuffled CV (rows ordered by source) gave an unfairly low F1 of 0.899 → fixed with shuffled stratified folds (CV F1 0.947, test F1 0.955).
- URL model: Complement Naive Bayes on hashed character 3–5-grams (ROC-AUC 0.943, PR-AUC 0.634 vs a 0.022 random baseline).
- Offline Model B with all page features (ROC-AUC 0.999) to measure the cost of real time.

## 3. DistilBERT (notebook 03)

*Summary of a separate supervision chat (not verbatim prompts).*

- DistilBERT fine-tuned 2 epochs on split A (validation F1 0.9835 → 0.9903).
- Hugging Face token stored in Kaggle Secrets.
- A 30-step DRY_RUN mode tested the pipeline before the full GPU run.
- Two failed background runs were debugged: a cell run without its imports, and an edit that merged two lines so that `EPOCHS = 2` ended up inside a comment.
- Result on C: F1 0.993, 114 errors.

## 4. Fusion and decision policy (notebook 04)

*Summary of a separate supervision chat (not verbatim prompts).*

- Fusion features = log-odds of the 3 scores + has_url; learned weights DistilBERT +4.76, Naive Bayes +2.67, URL +0.13, has_url −0.18.
- Fusion on C: 90 errors (vs 114 DistilBERT alone, 765 Naive Bayes alone).
- Thresholds chosen on B with out-of-fold scores: t_low = 0.12, t_high = 0.92 → 98.65% of phishing blocked, 17 attacks delivered (0.20%), 17 legitimate blocked (0.21%), quarantine load 1.24%.
- Error analysis: missed attacks are mostly polite commercial spam; several "legitimate blocked" emails look like mislabeled spam (label noise).
- A demo inbox of 40 unseen emails exported for the web app.

---

## 5. Prediction engine and parity test

**Goal:** run the trained models locally on Windows, in one reusable engine, and prove that it reproduces the Kaggle scores.

<details>
<summary>Prompt — 2026-11-23 — Python environment, prediction engine, parity test</summary>

````text
Context: I'm building a university Data Mining project, "Project 18 — Multi-Vector Anti-Phishing Firewall". The machine-learning part is finished (trained on Kaggle). My project root is the folder `phishing-firewall` (the current workspace). Its contents:

- models/nb_metadata.joblib      → scikit-learn Pipeline (CountVectorizer + MultinomialNB) trained on a "metadata document" text
- models/url_model.joblib        → scikit-learn Pipeline (HashingVectorizer char_wb 3-5 + ComplementNB) trained on normalized URLs
- models/fusion_logreg.joblib    → scikit-learn Pipeline (StandardScaler + LogisticRegressionCV) trained on 4 features
- models/policy.json             → {"t_low", "t_high", "features", "eps", ...}
- models/distilbert_body/        → fine-tuned DistilBERT (Hugging Face format: config.json, model.safetensors, tokenizer.json, tokenizer_config.json), 2 labels: 0 = Legitimate, 1 = Phishing
- data/demo_inbox.json           → 40 test emails with fields: email_id, source, true_label, sender, subject, body, nb_score, bert_score, url_score, has_url, fusion_score, action
- notebooks/ (4 Kaggle notebooks), figures/ (report figures)

I am a beginner on Windows. Explain each step briefly in simple terms, and never delete or move files without asking me first.

## TASK 1 — Python environment
1. Check my Python version. The models were trained with Python 3.13 on Kaggle; scikit-learn 1.6.1 needs Python ≤ 3.13. If my Python is 3.14 or newer, tell me and help me install Python 3.13 (keep my existing Python).
2. Create a virtual environment `.venv` in the project root and install, with EXACT versions where given (they must match the Kaggle training environment, otherwise the saved models may not load):
   - scikit-learn==1.6.1
   - transformers==5.20.2
   - torch==2.11.0 CPU version (use the PyTorch CPU index: --index-url https://download.pytorch.org/whl/cpu)
   - numpy (2.x), pandas, joblib, flask
3. Create `requirements.txt` with these packages.
4. Show me how to activate the environment and how to select it as the Python interpreter in VS Code.

## TASK 2 — Prediction engine: create `firewall/engine.py` (+ `firewall/__init__.py`)
A class `PhishingFirewall` that loads all models ONCE at startup (paths relative to the project root, DistilBERT on CPU, model.eval()), and a method `analyze(sender: str, subject: str, body: str) -> dict`.

The preprocessing MUST be an exact copy of the training notebooks. Use these functions verbatim:

```python
import re
import numpy as np
import pandas as pd

URL_PATTERN        = re.compile(r'(https?://[^\s<>"\']+|www\.[^\s<>"\']+)', re.IGNORECASE)
EMAIL_ADDR_PATTERN = re.compile(r'\S+@\S+')
ARTIFACT_PATTERN   = re.compile(r'\b(enron|ect|hou)\b')

def clean_body(text):
    text = str(text).lower()
    text = URL_PATTERN.sub(' urltoken ', text)
    text = EMAIL_ADDR_PATTERN.sub(' emailtoken ', text)
    text = ARTIFACT_PATTERN.sub(' ', text)
    return re.sub(r'\s+', ' ', text).strip()

def sender_domain(sender):
    if sender is None or (isinstance(sender, float) and np.isnan(sender)) or str(sender).strip() == '':
        return 'unknown'
    match = re.search(r'@([\w.-]+)', str(sender))
    return match.group(1).lower().strip('.') if match else 'unknown'

def url_count_bucket(n):
    if n == 0: return 'none'
    if n <= 2: return 'few'
    if n <= 5: return 'several'
    return 'many'

def build_metadata_doc(sender, subject, url_count):
    domain = sender_domain(sender)
    tld = domain.rsplit('.', 1)[-1] if domain != 'unknown' else 'unknown'
    subject = str(subject).lower() if subject else ''
    tokens = [
        subject,
        f"senderdomain_{domain.replace('.', '_').replace('-', '_')}",
        f"sendertld_{tld}",
        f"hassender_{'no' if domain == 'unknown' else 'yes'}",
        f"urlcount_{url_count_bucket(url_count)}",
    ]
    return ' '.join(tokens)

def normalize_url(url):
    url = str(url).lower().strip()
    url = re.sub(r'^https?://', '', url)
    return re.sub(r'^www\.', '', url)

def to_logit(p, eps):
    p = np.clip(np.asarray(p, dtype=float), eps, 1 - eps)
    return np.log(p / (1 - p))
```

Pipeline inside `analyze()`:
1. `urls = URL_PATTERN.findall(body)` on the RAW body; `url_count = len(urls)`; `has_url = 1 if url_count > 0 else 0`.
2. `nb_score = nb_model.predict_proba([build_metadata_doc(sender, subject, url_count)])[0, 1]`
3. `bert_score`: tokenize `clean_body(body)` with truncation=True, max_length=512; softmax of the logits; probability of class 1. Use torch.no_grad().
4. `url_score`: if there are URLs → max of `url_model.predict_proba([normalize_url(u) for u in urls])[:, 1]`, else 0.0. Also keep the per-URL scores.
5. Fusion features as a pandas DataFrame with columns in this exact order: `nb_logit = to_logit(nb_score)`, `bert_logit = to_logit(bert_score)`, `url_logit = to_logit(url_score) * has_url`, `has_url` (eps from policy.json). `fusion_score = fusion_model.predict_proba(features)[0, 1]`.
6. Action: "Block" if fusion_score >= t_high, "Quarantine" if fusion_score >= t_low, otherwise "Deliver" (thresholds from policy.json).
7. Return a dict: nb_score, bert_score, url_score, has_url, url_count, urls (list of {url, score}), fusion_score, action, and a short human-readable `reasons` list (e.g. which vectors scored high).

Add clear docstrings and comments (this code is graded as "documented source code").

## TASK 3 — Parity test: create `tests/check_parity.py`
Load the engine, run `analyze()` on the 40 emails of data/demo_inbox.json and compare with the scores stored in the file (computed on Kaggle). Note: when the stored subject is "(no subject)", pass an empty string instead (the training used an empty subject).
Print a table per email (stored vs recomputed fusion_score and action), then the maximum absolute difference for nb_score, bert_score, url_score and fusion_score, and the number of matching actions out of 40. Small differences on bert_score are normal (Kaggle used a GPU in FP16, here CPU FP32). Also print the average time per email.

Run the parity test and show me the full output.
````

</details>

**Result:**
- The only Python installed was 3.15, so Python 3.13.17 was installed next to it (per user, PATH unchanged), and `.venv` was created with it. The installed versions match Kaggle: scikit-learn 1.6.1, transformers 5.20.2, torch 2.11.0+cpu. `requirements.txt` pins them.
- `firewall/engine.py` and `firewall/__init__.py` were created, with the preprocessing copied unchanged from the notebooks.
- Before coding, the notebooks were read cell by cell. Finding: notebook 04 cut the demo-inbox bodies to 5,000 characters, so two emails could legitimately differ.
- Parity test: **40/40 matching actions**. Maximum differences: nb_score 5e-11, url_score 4e-11, bert_score 3.4e-4 (GPU FP16 vs CPU FP32), fusion_score 6.3e-4. About 285 ms per email on CPU.

---

## 6. Web interface

**Goal:** a Flask web application that shows the firewall working in real time, for the demonstration.

<details>
<summary>Prompt — 2026-11-23 — Flask web interface (3 pages + API)</summary>

````text
Great work on the engine and the parity test. Next: the web interface for the demonstration (the professor expects a web interface). Keep using the .venv (Python 3.13). Never delete or move existing files without asking me.

## Goal
A Flask web app that uses `firewall.PhishingFirewall` (load it ONCE at startup) and shows the multi-vector firewall working in real time. Plain HTML/CSS/JavaScript only (no build step, no frontend framework), in `templates/` and `static/`. Professional, clean, readable design suitable for a university demo; responsive. Consistent action colors everywhere: Deliver = green, Quarantine = orange, Block = red.

## Backend: `app.py` in the project root
- `GET /` → Analyze page
- `GET /inbox` → Live inbox simulation page
- `GET /performance` → Model performance page
- `POST /api/analyze` → JSON body {sender, subject, body} → returns the engine result as JSON. Validate input: body required, limit body length (e.g. 20,000 characters), clear JSON error messages.
- `GET /api/demo-inbox` → the 40 emails of data/demo_inbox.json (id, source, true_label, sender, subject, body)
- Serve the report figures from `figures/` (read-only route) for the performance page.
- Run with `python app.py` on http://127.0.0.1:5000, debug reloader OFF (so the models are not loaded twice). Print the URL at startup.

## Page 1: Analyze (`/`)
- Form: Sender, Subject, Body (large textarea), button "Analyze".
- Buttons "Load a phishing example" / "Load a legitimate example" that fill the form with a random email from the demo inbox of that true label.
- Result panel:
  - Big verdict badge: DELIVER / QUARANTINE / BLOCK with the fused phishing probability (%).
  - The 3 vectors as horizontal score bars: "Headers & metadata (Naive Bayes)", "Body language (DistilBERT)", "Links (URL model)" — with their probability.
  - A small explanation of the decision policy: thresholds t_low and t_high (read them from the engine/policy.json) shown on a 0–100% scale with the fused score marked on it.
  - The `reasons` list from the engine.
  - The list of URLs found in the email with their individual risk score.
  - Analysis time in ms.

## Page 2: Live inbox (`/inbox`)
This is the "real-time" demonstration.
- Three columns: "Inbox (Delivered)", "Quarantine", "Blocked", each with a live counter.
- Button "Start simulation" (and Pause / Reset). Speed selector (e.g. 0.5 s / 1 s / 2 s per email).
- The 40 demo emails "arrive" one by one: for each, the page calls POST /api/analyze LIVE (not the stored scores), shows a short "analyzing..." state, then places a card in the right column (card: sender, subject, fused score).
- Each card shows a small ✓ / ✗ marker comparing the action with the true label (correct = phishing in Quarantine/Block or legitimate in Inbox; quarantine of a legitimate email is counted as "held for review", not as an error).
- Clicking a card opens a detail modal with the same information as the Analyze result panel + the true label.
- At the end: a summary bar (phishing blocked, attacks delivered, legitimate delivered, legitimate blocked, quarantined, average analysis time).

## Page 3: Performance (`/performance`)
- Short architecture explanation (3 vectors → Logistic Regression fusion → Deliver / Quarantine / Block), drawn with simple HTML/CSS boxes and arrows.
- The comparison table from data/model_comparison_C.csv (split C, 16,498 unseen emails), with the fusion row highlighted.
- The decision policy numbers: t_low = 0.12, t_high = 0.92 (read from policy.json); on split C: 98.65% of phishing blocked, 17 attacks delivered (0.20%), 98.46% of legitimate delivered, 17 legitimate blocked (0.21%), quarantine load 1.24%.
- A gallery of the figures in figures/ with a caption for each.

## Navigation & quality
- A top navigation bar on every page: project title "Multi-Vector Anti-Phishing Firewall" + links to the 3 pages.
- Small footer: "Data Mining — Project 18".
- Documented code: docstrings in app.py, comments in the JS and CSS.

## Testing
1. Start the server, then (from a second terminal or a small script) call POST /api/analyze with one phishing and one legitimate demo email and show me the JSON responses.
2. Check that the 3 pages load without errors (HTTP 200) and that /api/demo-inbox returns 40 emails.
3. Tell me exactly how to start the app myself and which URL to open.
4. Update requirements.txt if you added anything.
````

</details>

**Result:**
- `app.py`, `templates/` (4 pages including the shared layout) and `static/` (CSS + 3 scripts) were created. Models load once; the debug reloader is off; a lock protects the shared models.
- The API validates input: missing or empty body → 400, body over 20,000 characters → 413, non-JSON → 400.
- Tests: the 3 pages and all static files returned HTTP 200, `/api/demo-inbox` returned 40 emails. A headless browser ran the full 40-email simulation with no JavaScript error. Final counts: 17 delivered / 6 quarantined / 17 blocked, matching the Kaggle actions.
- Two bugs found during browser testing were fixed: Pause let the email being analyzed still land in a folder, and the missing favicon caused a 404.

<details>
<summary>Prompt — 2026-11-24 — fix errors in base.html and a terminal error</summary>

````text
fix all the exissting error in base.html and the

try again.
At line:1 char:1
+ .\.venv\Scripts\python.exe app.py
+ ~~~~~~~~~~~~~~~~~~~~~~~~~~
    + CategoryInfo          : ObjectNotFound: (.\.venv\Scripts\python.exe:String) [],  
   CommandNotFoundException
    + FullyQualifiedErrorId : CommandNotFoundException
 
PS C:\Users\<user>\Documents\UNI\01_UNI_2027\DM>
````

</details>

**Result:**
- The terminal error came from running the command in the parent `DM` folder instead of `phishing-firewall`; the fix is to `cd phishing-firewall` first.
- The two "errors" in `base.html` were false alarms from VS Code's JavaScript checker, which cannot read a Jinja placeholder inside a `<script>` tag. The thresholds are now passed as `data-t-low` / `data-t-high` attributes on `<body>` and read by `common.js`. VS Code's Problems panel became empty; the browser test passed again.

<details>
<summary>Prompt — 2026-11-24 — interface fixes after review in the browser</summary>

````text
I reviewed the 3 pages in my browser. Please fix these issues (keep everything else as it is, and don't delete or move other files):

1. PERFORMANCE PAGE — FIGURES BLANK (critical): only the first 2 of the 14 figures display; the 12 others show an empty box. Find the cause (lazy loading, wrong path, image size, CSS height…), fix it so ALL 14 figures always display, and verify each figure URL returns HTTP 200 and is visible on the page.

2. PERFORMANCE PAGE — TABLE CUT OFF (critical): the comparison table overflows on the right; the "Errors" column is hidden. Make the full table visible at normal laptop widths (≥1024 px) without horizontal cutting: tighter column padding / font size, shorter header labels if needed. On small screens, allow a horizontal scroll inside the table container instead of cutting. Keep the fusion row highlighted.

3. PERFORMANCE PAGE — ARCHITECTURE DIAGRAM: the 3 detection vectors (Headers & metadata / Body language / Links) are stacked vertically, which suggests they run one after another. They run IN PARALLEL on the same email. Redraw: "Incoming email" at the top → arrows fanning out to the 3 vector boxes SIDE BY SIDE in one row (each showing its model and output score name: nb_score, bert_score, url_score) → arrows converging into the "Fusion — Logistic Regression" box → the 3 actions Deliver / Quarantine / Block SIDE BY SIDE in one row with their thresholds. Stack vertically only on phone widths.

4. RESPONSIVE LAYOUT FOR LAPTOP/PROJECTOR:
   - Analyze page: on screens ≥ 1100 px, put the form on the left and the result panel on the right (two columns), so the verdict is visible without scrolling. Stack only on smaller screens.
   - Live inbox page: show the 3 folders (Inbox / Quarantine / Blocked) as 3 columns side by side on screens ≥ 900 px, each column scrolling independently with a fixed height, so the whole simulation is visible at once.

5. POLISH:
   - Decision policy cards: make the 5 cards the same size and style (value on top, e.g. "1.24%", label below, e.g. "Quarantine load (of all emails)").
   - Figures: clicking a figure opens it enlarged in a modal/lightbox (close with ✕, click outside, or Esc).

Test at widths 1366 px and 1920 px (and quickly at phone width), take screenshots, check them yourself for visual problems, then tell me what you changed.
````

</details>

**Result:**
- **Blank figures:** caused by lazy loading combined with a full-page screenshot that never scrolls. Figures now load immediately; all 14 figure URLs return HTTP 200 and all 14 load at every tested width.
- **Table:** tighter padding and wrapping model names; all 8 columns fit from 800 px; horizontal scroll inside the box on phones.
- **Architecture diagram:** redrawn with fan-out / fan-in connectors, vectors and actions side by side.
- **Layout:** Analyze page in two columns from 1100 px; inbox folders side by side from 900 px with a screen-dependent fixed height and independent scrolling.
- **Polish:** equal policy cards; figure lightbox (✕, click outside, Esc).
- Tested with a headless browser at 1366, 1920, 800 and 390 px. Note: the user's browser window was about 800 px wide, below the requested two-column breakpoints.

---

## 7. Documentation and organization

**Goal:** document the project and organize the folder so the repository can be published for the professor.

<details>
<summary>Prompt — 2026-11-24 — README, .gitignore, Git commits and GitHub publishing (postponed)</summary>

````text
The web interface works. Next: documentation and publishing the project on GitHub. I'm a complete beginner with Git and GitHub: explain each step simply, and never delete or move files without asking me.

## TASK 1 — README.md (project root)
Write a professional README in English with:
1. Title "Multi-Vector Anti-Phishing Firewall" — Data Mining module, Project 18; authors: ask me for the names.
2. Objective: real-time analysis of incoming emails to block social-engineering attempts.
3. Architecture: 3 detection vectors → Logistic Regression fusion → Deliver / Quarantine / Block (a simple diagram in a code block or Mermaid).
   - Headers & metadata → Multinomial Naive Bayes
   - Email body → fine-tuned DistilBERT (Transformer)
   - Links → Complement Naive Bayes on URL character n-grams
4. Datasets: Phishing Email Dataset (Kaggle, naserabdullahalam — 82,486 emails from 6 corpora) and Malicious and Benign Webpages (Kaggle, aksingh2411 — 1.56M pages). Mention that label 1 means malicious email (phishing + spam).
5. Methodology: A/B/C split (60/20/20, stratified by source and label) with blending; log-odds features for the fusion; thresholds chosen on B with out-of-fold scores.
6. Results on split C (16,498 unseen emails) — read the table from data/model_comparison_C.csv — and the decision-policy results: t_low = 0.12, t_high = 0.92; 98.65% of phishing blocked; 17 attacks delivered (0.20%); 98.46% of legitimate delivered; 17 legitimate blocked (0.21%); quarantine load 1.24%. Fusion: 90 errors vs 114 for DistilBERT alone and 765 for Naive Bayes alone.
7. Key findings: source bias and corpus artifacts, domain shift of the URL model (Model A URL-only ROC-AUC 0.943 vs Model B all page features 0.999 — the cost of real time), probable label noise in the dataset, missed attacks are mostly polite commercial spam.
8. Repository structure (tree) and the order of the notebooks (01 → 04), each with one line of description.
9. How to run the web app on Windows: Python 3.13, create .venv, pip install -r requirements.txt, where to put the model files, python app.py, open http://127.0.0.1:5000. Include the 3 pages.
10. Models: explain that large model files are not stored in the repository and must be downloaded from the Kaggle notebooks' Output tabs into models/ (list exactly which file goes where).
11. Limitations and future work.
Embed 3–4 key figures from figures/ in the README.

## TASK 2 — .gitignore
Exclude: .venv/, __pycache__/, *.pyc, IDE files, and any model file larger than 50 MB (check the real sizes of everything in models/ first and tell me which files are excluded — model.safetensors at ~268 MB must be excluded since GitHub rejects files over 100 MB). Keep small files like policy.json, config.json and tokenizer files if they are small.

## TASK 3 — Git setup
1. Check that Git is installed and configured. If user.name / user.email are not set, ask me for them and configure them.
2. Initialize a Git repository in the project root (branch name: main).

## TASK 4 — Commits in logical parts (real dates, no date manipulation)
Create separate commits in this order, each with a clear message:
1. "Project setup: structure, requirements, .gitignore"
2. "EDA notebook (01) and exploration figures"
3. "Preprocessing, Naive Bayes metadata model and URL model (notebook 02)"
4. "DistilBERT fine-tuning on email bodies (notebook 03)"
5. "Logistic Regression fusion, decision policy and error analysis (notebook 04) + demo inbox and results"
6. "Prediction engine (firewall/) and parity test with Kaggle scores"
7. "Flask backend (app.py) with analysis API"
8. "Web interface: Analyze, Live inbox and Performance pages"
9. "README documentation"
Show me `git log --oneline` at the end.

## TASK 5 — Publish on GitHub
1. Explain how to create an EMPTY repository on github.com (name suggestion: anti-phishing-firewall; no README, no .gitignore, no license, because we already have them). Ask me whether it should be public, or private with my professor added as a collaborator.
2. Wait for me to give you the repository URL.
3. Add it as the remote "origin" and push the main branch. If GitHub asks me to sign in, explain what will happen (browser sign-in window) and let me do the sign-in myself.
4. Confirm the push and give me the link to the repository.
````

</details>

**Result:** interrupted by the user after the first read-only checks (Git 2.56 installed and configured; model sizes measured: `model.safetensors` is about 255 MB and must be excluded). Postponed until the interface fixes and the folder organization were done. No Git command was run.

<details>
<summary>Prompt — 2026-11-24 — conclusion cell for notebook 03</summary>

````text
Small documentation fix in notebooks/03-distilbert-body.ipynb (downloaded from Kaggle, outputs included). Don't change, re-run or delete any existing cell or output, and don't touch other files.

Add ONE new Markdown cell at the very end of the notebook, titled "## 7. Conclusions of notebook 03", in the same style as the other conclusion cells of notebooks 02 and 04. Fill it with the REAL numbers, read from the saved outputs of this notebook (Code 5 training history and Code 6 evaluation). Do not invent any number: if a value is not in the outputs, leave it out.

Content of the cell:
1. Training summary: model distilbert-base-uncased, fine-tuned 2 epochs on split A (47,016 training emails, 2,475 validation emails), max length 512 tokens (77.2% of emails read entirely), batch 16, learning rate 2e-5 with warmup + linear decay, FP16 on a Tesla T4; the training loss and validation accuracy/F1 per epoch (from the history table), and which epoch was kept as best.
2. Results on split C (16,498 unseen emails) in a small table: accuracy, precision, recall, F1, ROC-AUC, PR-AUC, number of errors, and the confusion-matrix counts (true legitimate, false positives, missed phishing, true phishing).
3. The per-source table (accuracy and phishing recall per source) from the outputs.
4. Interpretation (3–4 bullets): DistilBERT is by far the strongest single vector (114 errors vs 765 for Naive Bayes metadata); reading the body in context captures manipulative language that keyword counts miss; it confirms the EDA motivation for a Transformer; its scores (bert_score for B and C) are exported to data/scores_bert.parquet for the fusion notebook.
5. "Next: notebook 04 — Logistic Regression fusion."

After saving, check that the notebook is still valid JSON (it must open in VS Code / Jupyter without errors), and show me the text of the new cell.
````

</details>

**Result:**
- One Markdown cell was appended. The 13 existing cells, their outputs and the notebook metadata were verified unchanged.
- Every number was read from the saved outputs. The confusion-matrix counts (7,869 / 51 / 63 / 8,515) were read from the figure embedded in the notebook and cross-checked against the classification report. The 10% warmup was left out because it is not in an output.
- The notebook passed `nbformat` validation.

<details>
<summary>Prompt — 2026-11-25 — first request to organize the DM folder (stopped by the user)</summary>

````text
so before going in git and github , iwant you to organize the whole folder DM, remove the file i dont need them in project , fuse prompts files md with mention the exact part , organize skills and everything carefully , dont ever destroy or remove from the frontend and back end , organize everythig to be like it destined to the professional comapany teams, the whole idea of pushing into github is so the professor can track our work me and my friend , soi want you to do what i asked beloow, dont ever push to github yet , until i ask you
````

</details>

**Result:** the user stopped the inspection and replaced this request with the detailed two-phase prompt below.

<details>
<summary>Prompt — 2026-11-25 — professional reorganization, two phases</summary>

````text
# Task: professional reorganization of my DM folder (NO Git, NO GitHub)

## Context
This is my university Data Mining project: "Project 18 — Multi-Vector Anti-Phishing Firewall" (Naive Bayes on headers/metadata, fine-tuned DistilBERT on the email body, URL model, Logistic Regression fusion, Deliver / Quarantine / Block policy, Flask web interface). The work is DONE and WORKS: the parity test gives 40/40 matching actions, and the web app (Analyze, Live inbox, Performance pages) works.

The parent folder is DM (C:\Users\<user>\Documents\UNI\<user>\DM). It contains the project folder `phishing-firewall`, plus other things: a Kaggle backup folder, the course brief PDF, markdown files with the prompts I used during development, possibly Claude Code skills/settings folders, zips and leftovers.

Later, ONLY the project folder will become a Git repository and be pushed to GitHub, so my professor can track the work of our 2-person team. The repository must look like it was built by a professional engineering team: clean, documented, logical, nothing useless inside.

## Absolute safety rules
1. NEVER push, commit or run any git command. No `git init` either. We do Git later, in a separate step.
2. NEVER permanently delete anything. Anything to remove is MOVED to `DM\_archive\` (keeping its original sub-path) so I can review it and delete it myself later.
3. NEVER change the logic of the backend (app.py, firewall/) or the frontend (templates/, static/). If a file must move, update ONLY the paths that reference it, and prove nothing broke (rule 5).
4. Work in 2 phases: Phase 1 = read-only inspection + plan → STOP and wait for my approval → Phase 2 = execute the approved plan.
5. After Phase 2, verify: (a) `.venv\Scripts\python.exe tests\check_parity.py` still gives 40/40 matching actions; (b) the app starts, every page and API route returns HTTP 200, `/api/demo-inbox` returns 40 emails, and all 14 figures load on the Performance page. If anything fails, fix the paths or roll back the move.
6. Never put secrets (tokens, passwords, API keys) in any file. If you find one anywhere, tell me and do not copy it.
7. The `.venv` stays where it is (moving a virtual environment breaks it). If the project folder itself would have to move, ask me first.

## PHASE 1 — Inspection and plan (read-only, change nothing)
1. List the complete DM tree (exclude the inside of .venv), with the size of each file and the total size of each folder.
2. Classify EVERY item into one of these categories, with a one-line reason:
   - **REPO**: belongs in the project repository (code, notebooks, small models, demo data, figures, docs).
   - **WORKSPACE**: useful to me but must NOT go to GitHub (course brief PDF, Kaggle backups, large data files, raw notes, AI/tool settings) → goes to `DM\_workspace\`.
   - **ARCHIVE**: duplicates, zips already extracted, temporary files, leftovers → goes to `DM\_archive\`.
   - **QUESTION**: you are not sure → ask me.
3. Prompt markdown files: find every markdown file containing prompts or instructions I used during development. Propose ONE merged file, `development-log.md`, organized by project phase in chronological order (example sections: 0. Planning, 1. EDA, 2. Preprocessing + Naive Bayes + URL model, 3. DistilBERT, 4. Fusion and decision policy, 5. Prediction engine and parity test, 6. Web interface, 7. Documentation). For each section: the goal, the prompt(s) used (cleaned up, verbatim content preserved), and the result/decision obtained. Remove exact duplicates; keep everything else. ASK me whether this file goes inside the repository (`docs/development-log.md`) or stays private in `DM\_workspace\`. The originals go to `_archive`.
4. Skills / tool settings (e.g. `.claude\`, skills folders, editor settings): list them, explain what each one is, and propose where it belongs (normally outside the repository, or in the repository but excluded via .gitignore). Don't break anything Claude Code needs to keep working in this folder.
5. Propose the TARGET STRUCTURE. Starting point (adapt it to what really exists, and justify every difference):

```
DM\
├── phishing-firewall\            ← the future Git repository (only this goes to GitHub)
│   ├── README.md                 (written later, in the Git step)
│   ├── requirements.txt
│   ├── app.py                    ← Flask entry point (keep at root unless moving it is clearly better and safe)
│   ├── firewall\                 ← prediction engine (backend logic)
│   ├── templates\  static\       ← frontend (keep where Flask expects them)
│   ├── tests\                    ← parity test
│   ├── notebooks\                ← 01-eda, 02-preprocessing-nb-url, 03-distilbert-body, 04-fusion-logreg
│   ├── models\                   ← trained models + models\README.md (what each file is, where the large one is downloaded from)
│   ├── data\                     ← demo_inbox.json, model_comparison_C.csv + data\README.md (origin of each file)
│   ├── figures\                  ← the 14 report figures (served by the Performance page)
│   └── docs\
│       ├── architecture.md       ← system design: 3 vectors → fusion → policy, data flow, file map
│       ├── project-structure.md  ← what each folder/file is for
│       └── (development-log.md, only if I say yes)
├── _workspace\                   ← private, never on GitHub
│   ├── course\                   (DM_projects PDF)
│   ├── kaggle-backup\            (Kaggle outputs, parquet files, raw downloads)
│   └── tools\                    (AI/tool settings, skills, if they don't need to stay elsewhere)
└── _archive\                     ← items queued for deletion after my review
```

6. Professional conventions to propose, and apply in Phase 2 if I approve:
   - Consistent lowercase-hyphen file names for docs/notebooks (keep the 01–04 order prefixes); never rename Python modules or files referenced by code without updating the references.
   - A short README.md in models\ and data\.
   - `docs\architecture.md` and `docs\project-structure.md`, written from the REAL code and notebooks (read them; invent nothing).
   - Do NOT write any document about who did what in the team: I will provide that information myself later.
7. Show me the plan as 3 tables:
   - "Keep in repo" (item → final location)
   - "Move to _workspace" (item → final location)
   - "Move to _archive" (item → reason)
   then the questions you have, and the final target tree. Then STOP and wait for my answer.

## PHASE 2 — Execute (only after I approve)
1. Apply the approved moves exactly. Create the docs (models\README.md, data\README.md, docs\architecture.md, docs\project-structure.md, and development-log.md where I decided).
2. Update any path in the code or docs that a move affected (only paths, no logic).
3. Run the verifications of safety rule 5 and show me the results.
4. Show the BEFORE and AFTER trees side by side, the list of every move done, and what is waiting in `_archive` for me to delete manually.
5. Remind me that Git/GitHub has NOT been touched.
````

</details>

**Result (Phase 1):**
- The real folder is `…\01_UNI_2027\DM`; the path in the prompt did not exist.
- DM contained the project, `DM_backup_kaggle` (723 MB) and the course PDF. No prompt markdown files, skills or tool settings were found inside DM.
- Duplicate check by file hash: the 4 zips were identical to their extracted folders; the backup figures, models, data and notebooks 01/02/04 were identical to the project files; the loose `__results___` images were the images already embedded in the notebooks.
- Secret scan: nothing found (the Hugging Face token is read from Kaggle Secrets and is not written in any file).
- A plan with 3 tables and 5 questions was presented; nothing was moved.

<details>
<summary>Prompt — 2026-11-25 — full health check (interrupted by the user to approve Phase 2 first)</summary>

````text
# Task: full health check of the project after the reorganization (NO Git, NO GitHub)

The DM folder was just reorganized. Before we go further, I want proof that the whole project still works exactly as before. Rules:
- Do NOT run any git command and do NOT push anything.
- Do NOT change any code. If a check fails, explain the cause and propose the fix, then WAIT for my approval before changing anything (only paths may need fixing, never logic).
- Do NOT delete or move any file.
- Use the project's virtual environment (.venv, Python 3.13) for everything.

## Checks to run, in this order

### 1. Structure
- Show the final tree of the project folder (exclude the inside of .venv and __pycache__), with file sizes.
- Confirm these exist: app.py, firewall/engine.py, firewall/__init__.py, templates/, static/, tests/check_parity.py, requirements.txt, the 4 notebooks, data/demo_inbox.json, data/model_comparison_C.csv, the 14 figures, and in models/: nb_metadata.joblib, url_model.joblib, fusion_logreg.joblib, policy.json, distilbert_body/ (config.json, model.safetensors, tokenizer.json, tokenizer_config.json).
- Search the code, templates, JS and docs for any reference to an old path or a file that no longer exists at that path, and list what you find.

### 2. Environment
- Python version of .venv (must be 3.13.x).
- Installed versions of scikit-learn (1.6.1), transformers (5.20.2), torch (2.11.0+cpu), numpy, pandas, joblib, flask; run `pip check`.
- Read models/policy.json: confirm t_low = 0.12 and t_high = 0.92.

### 3. Notebooks
- Validate the 4 notebooks with nbformat (valid JSON and format), WITHOUT running them. Report the number of cells in each.

### 4. Engine parity test
- Run `tests/check_parity.py`. Expected: 40 / 40 matching actions, fusion_score max difference < 0.001. Show the summary lines.

### 5. Web application (end to end)
Start the app in the background, then test:
- GET /, /inbox and /performance → HTTP 200.
- GET /api/demo-inbox → 40 emails.
- All 14 figure URLs used by the Performance page → HTTP 200.
- POST /api/analyze with:
  a) one phishing and one legitimate email from the demo inbox;
  b) these 2 hand-written emails, which were never in the dataset (show action, fusion_score and the 3 vector scores for each):
     - EMAIL A — sender: "PayPal Security <security@paypa1-login.com>", subject: "Urgent: your account will be suspended", body: "Dear customer,\n\nWe detected unusual activity on your account. Your account will be suspended within 24 hours unless you verify your identity immediately.\n\nClick here to confirm your password and billing information:\nhttp://paypa1-login.com/verify\n\nFailure to verify will result in permanent account closure.\n\nPayPal Security Team". Expected: Block or Quarantine.
     - EMAIL B — sender: "Karim Benali <karim.benali@example.edu>", subject: "Meeting moved to Thursday", body: "Hi everyone,\n\nThe project meeting is moved to Thursday at 10am in room B12, because the lab is booked on Wednesday.\n\nPlease bring your progress notes on the data preprocessing part. We will also plan the report structure.\n\nSee you Thursday,\nKarim". Expected: Deliver.
  c) the error cases: missing body (400), body over 20,000 characters (413), non-JSON request (400).
- In a headless browser: open the 3 pages, run the full Live inbox simulation (fastest speed), and confirm there is no JavaScript error and the final counts are 17 delivered / 6 quarantined / 17 blocked.
- Stop the server when done, so port 5000 is free.

### 6. Safety
- Search all project files (excluding .venv) for secrets: Hugging Face tokens (hf_...), API keys, passwords. Report any finding WITHOUT printing the secret itself.
- Confirm no .git folder was created.

## Final report
1. A table: check → PASS / FAIL → details.
2. If everything passes, write a short `docs/how-to-run.md` (create docs/ if it doesn't exist) with the exact Windows PowerShell commands to:
   - open a terminal in the project folder,
   - activate the environment,
   - run the parity test,
   - start the web app and open it in the browser (http://127.0.0.1:5000),
   - stop the app,
   - what to do if PowerShell blocks the activation script.
3. Show me those commands in your answer as well, in copy-paste-ready code blocks.
````

</details>

**Result:** the check found that the reorganization had not been executed yet (Phase 2 was still waiting for approval). The structure check passed: all 21 required files and the 14 figures were present, and no `.git` folder existed. The user then interrupted to give the Phase 2 answers.

<details>
<summary>Prompt — 2026-11-25 — answers to the 5 questions and Phase 2 approval</summary>

````text
My answers to its 5 questions:

Prompt files: option b, plus a summary I wrote of the planning and Kaggle phases (those happened in this chat, not in Claude Code). It's included in the prompt below.
Development log location: I set it to inside the repo (docs/development-log.md), which is the transparent choice. If you prefer private, change REPOSITORY to PRIVATE in the prompt before pasting.
Safety copy of the models: yes, keep it. If you deleted it, your laptop would hold the only copy of the 255 MB model.
Kaggle links: your notebooks are private. For now, the README says the large model comes from notebook 03's Kaggle output; at the Git step, I'll show you how to attach it to a GitHub Release, so the professor can download it with one click.
PDF rename + archive screenshots: yes to both.
````

````text
Your Phase 1 plan is approved. Answers to your questions:

1. PROMPT FILES → option b. Build `development-log.md` from the prompts I sent you in our Claude Code sessions (verbatim content, cleaned formatting), in chronological sections. The earlier phases (planning and the 4 Kaggle notebooks) were done in a separate chat with my supervisor; use the summary below for those sections, and label them clearly: "Summary of a separate supervision chat (not verbatim prompts)". Do not invent anything beyond this summary and our sessions.

   SUMMARY FOR SECTIONS 0–4:
   [The summary is reproduced in sections 0–4 of this log.]

2. DEVELOPMENT LOG LOCATION → REPOSITORY: `phishing-firewall/docs/development-log.md`.

3. MODEL BACKUP → YES, keep a safety copy of the Kaggle models in `_workspace\kaggle-backup\models\` instead of archiving it.

4. KAGGLE LINKS → my notebooks are private. In models/README.md, write that the large file `model.safetensors` (~255 MB) is not stored in the repository and comes from the Output of Kaggle notebook 03 (`03_DistilBERT_body`, folder `models/distilbert_body/`). Add a clearly marked placeholder line "Download link: (added at the Git/GitHub step)". We will attach the file to a GitHub Release later.

5. YES: rename the PDF to `DM_projects.pdf` in `_workspace\course\`, and archive the `screen shot tests` folder.

Now execute Phase 2 exactly as planned, following all the safety rules (no git commands, nothing permanently deleted, no code logic changed). Write docs/architecture.md, docs/project-structure.md, models/README.md and data/README.md from the REAL code and notebooks. Then run the verifications (parity test 40/40, all pages and API routes HTTP 200, 40 demo emails, 14 figures loading), and show me the BEFORE/AFTER trees, the list of every move, and what is waiting in _archive for my manual review.
````

</details>

**Result (Phase 2):**
- 14 moves, nothing deleted: the course PDF and the unique Kaggle files (parquet files, original notebook 03, Hugging Face metadata, safety copy of the models) went to `DM\_workspace\`; duplicates, zips and the old screenshots went to `DM\_archive\`.
- No code file moved, so no path in the code changed.
- New documentation: `models/README.md`, `data/README.md`, `docs/architecture.md`, `docs/project-structure.md` and this log.
- Verification after the moves: parity test 40/40 matching actions (fusion_score max difference 6.3e-4); every page, static file and API route returned the expected HTTP status; `/api/demo-inbox` returned 40 emails; all 14 figures loaded in a headless browser with no JavaScript error; no code file was modified; no secret and no `.git` folder found.
