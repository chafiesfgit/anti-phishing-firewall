# Project structure

```
phishing-firewall/
├── app.py                     Flask web application: pages, JSON API, figure route
├── requirements.txt           Pinned Python dependencies (must match the Kaggle versions)
│
├── firewall/                  Prediction engine (backend logic)
│   ├── __init__.py            Exposes PhishingFirewall
│   └── engine.py              Preprocessing (copied from the notebooks), 3 vectors, fusion, policy
│
├── templates/                 HTML pages rendered by Flask (Jinja2)
│   ├── base.html              Shared layout: top bar, footer, thresholds passed to the JavaScript
│   ├── analyze.html           Page 1: analyze one email
│   ├── inbox.html             Page 2: live inbox simulation
│   └── performance.html       Page 3: architecture, results, decision policy, figures
│
├── static/                    Files sent to the browser as they are
│   ├── css/style.css          Design, action colors, responsive layout
│   └── js/
│       ├── common.js          API calls, formatting, result panel (shared by pages 1 and 2)
│       ├── analyze.js         Analyze page logic
│       ├── inbox.js           Live inbox simulation (start, pause, reset, modal, summary)
│       └── performance.js     Figure lightbox
│
├── tests/
│   └── check_parity.py        Runs the engine on the 40 demo emails and compares with the Kaggle scores
│
├── notebooks/                 Kaggle notebooks, run in this order (outputs included)
│   ├── 01-eda.ipynb
│   ├── 02-preprocessing-nb-url.ipynb
│   ├── 03-distilbert-body.ipynb
│   └── 04-fusion-logreg.ipynb
│
├── models/                    Trained models + policy (see models/README.md)
│   ├── README.md
│   ├── nb_metadata.joblib
│   ├── url_model.joblib
│   ├── fusion_logreg.joblib
│   ├── policy.json
│   └── distilbert_body/       config.json, tokenizer.json, tokenizer_config.json, model.safetensors*
│
├── data/                      Small data files used by the app (see data/README.md)
│   ├── README.md
│   ├── demo_inbox.json
│   └── model_comparison_C.csv
│
├── figures/                   14 report figures exported by the notebooks, shown on the Performance page
│
├── deliverables/
│   ├── report/                Technical report: report.pdf, LaTeX sources (main.tex, sections/, references.bib), figures
│   ├── presentation/          Academic presentation (.pptx), speaker script, build script, assets
│   └── pitch/                 Pitch deck (Project18_Pitch.pptx), pitch script, professional Q&A, build script, assets
│
└── docs/
    ├── architecture.md        System design, data flow, training pipeline, file map
    ├── how-to-run.md          Windows PowerShell commands to run the parity test and the web app
    ├── project-structure.md   This file
    └── development-log.md     Development history by phase: goals, decisions and results
```

\* `model.safetensors` (~255 MB) is not stored in the repository; see [`../models/README.md`](../models/README.md).

## The notebooks

| Notebook | Content |
|---|---|
| `01-eda.ipynb` | Exploratory analysis of the Phishing Email Dataset (6 sources, 82,486 emails) and the Malicious and Benign Webpages dataset: structure, data quality, class balance, text length, link extraction, frequent words, urgency vocabulary, webpage features, design decisions |
| `02-preprocessing-nb-url.ipynb` | Body cleaning, metadata document, A/B/C split; Naive Bayes metadata model; URL model (real time, URL text only); offline page model for comparison |
| `03-distilbert-body.ipynb` | Tokenization analysis, fine-tuning of DistilBERT on split A (Kaggle T4 GPU), evaluation on split C, export of `bert_score` |
| `04-fusion-logreg.ipynb` | Logistic Regression fusion, comparison with the single models, decision thresholds, error analysis, demo inbox export |

## The web pages

| URL | Template | Script | Content |
|---|---|---|---|
| `/` | `analyze.html` | `analyze.js` | Form, example loader, verdict, 3 vector scores, policy scale, reasons, links, analysis time |
| `/inbox` | `inbox.html` | `inbox.js` | The 40 demo emails analyzed live and sorted into Inbox / Quarantine / Blocked |
| `/performance` | `performance.html` | `performance.js` | Architecture diagram, model comparison on split C, policy results, figure gallery |

| API route | Method | Returns |
|---|---|---|
| `/api/analyze` | POST | Engine result for `{sender, subject, body}` + `elapsed_ms`, `t_low`, `t_high` |
| `/api/demo-inbox` | GET | The 40 demo emails (id, source, true_label, sender, subject, body) |
| `/figures/<name>.png` | GET | One report figure (read-only, PNG only) |

## Local files that are not part of the repository

| Item | Why |
|---|---|
| `.venv/` | Local Python virtual environment; recreate it with `pip install -r requirements.txt` |
| `__pycache__/` | Python bytecode cache, regenerated automatically |
| `models/distilbert_body/model.safetensors` | Larger than GitHub's 100 MB file limit |
