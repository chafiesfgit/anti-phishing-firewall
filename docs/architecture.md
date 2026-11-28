# Architecture

The firewall analyzes an incoming email with **three independent detection vectors** that run on the same email in parallel. A **Logistic Regression** fuses their three probabilities into one phishing probability, and a **decision policy** with two thresholds turns it into an action: **Deliver**, **Quarantine** or **Block**.

```mermaid
flowchart TD
    E["Incoming email<br/>sender · subject · body"]
    E --> V1["Headers & metadata<br/>Multinomial Naive Bayes<br/>nb_score"]
    E --> V2["Body language<br/>fine-tuned DistilBERT<br/>bert_score"]
    E --> V3["Links<br/>Complement Naive Bayes on URL n-grams<br/>url_score"]
    V1 --> F["Fusion — Logistic Regression<br/>on the log-odds of the 3 scores + has_url<br/>fusion_score"]
    V2 --> F
    V3 --> F
    F --> D["Deliver<br/>fusion_score < 0.12"]
    F --> Q["Quarantine<br/>0.12 ≤ fusion_score < 0.92"]
    F --> B["Block<br/>fusion_score ≥ 0.92"]
```

## 1. The three detection vectors

All preprocessing functions in [`firewall/engine.py`](../firewall/engine.py) are exact copies of the training notebooks, so the models receive the same input format as during training.

| | Vector 1 — Headers & metadata | Vector 2 — Body language | Vector 3 — Links |
|---|---|---|---|
| **Input** | Sender, subject, number of links | Body text | Every link found in the raw body |
| **Preprocessing** | `build_metadata_doc()`: lower-cased subject + tokens `senderdomain_…`, `sendertld_…`, `hassender_yes/no`, `urlcount_none/few/several/many` | `clean_body()`: lower case, links → `urltoken`, e-mail addresses → `emailtoken`, Enron artifacts (`enron`, `ect`, `hou`) removed, whitespace collapsed | `normalize_url()`: lower case, `http(s)://` and `www.` removed |
| **Model** | `CountVectorizer` (1–2-grams) + `MultinomialNB` | `distilbert-base-uncased` fine-tuned for 2 classes, input truncated to 512 tokens | `HashingVectorizer` (char_wb 3–5-grams) + `ComplementNB` |
| **Output** | `nb_score` | `bert_score` (softmax probability of class 1) | `url_score` = maximum over the links, 0.0 if there is no link; per-link scores are also returned |
| **Model file** | `models/nb_metadata.joblib` | `models/distilbert_body/` | `models/url_model.joblib` |

Links are extracted with `URL_PATTERN` (`http(s)://…` or `www.…`) on the **raw** body, before cleaning replaces them by `urltoken`.

## 2. Fusion

The fusion model (`models/fusion_logreg.joblib`: `StandardScaler` + `LogisticRegressionCV`) receives four features, in the order stored in `models/policy.json`:

| Feature | Definition |
|---|---|
| `nb_logit` | `log(p / (1 − p))` of `nb_score`, after clipping p to [eps, 1 − eps] with eps = 1e-6 |
| `bert_logit` | same transformation of `bert_score` |
| `url_logit` | same transformation of `url_score`, multiplied by `has_url` (0 when the email has no link, so a missing link is not mistaken for a "very safe" link) |
| `has_url` | 1 if the body contains at least one link, else 0 |

Log-odds are used so that very confident scores (0.999 vs 0.99999) stay distinguishable instead of being squeezed near 1. Learned weights (standardized features, notebook 04): DistilBERT +4.76, Naive Bayes +2.67, URL +0.13, has_url −0.18.

## 3. Decision policy

| Action | Rule | Purpose |
|---|---|---|
| **Deliver** | `fusion_score < t_low` (0.12) | Safe email, reaches the inbox |
| **Quarantine** | `t_low ≤ fusion_score < t_high` | Uncertain, held for human review |
| **Block** | `fusion_score ≥ t_high` (0.92) | Confident phishing, rejected |

The thresholds were chosen on split B with out-of-fold fusion scores: `t_high` is the lowest threshold where at least 99.8% of blocked emails are phishing, `t_low` the highest threshold where at most 0.3% of phishing emails are delivered.

## 4. Training pipeline (Kaggle notebooks)

The emails are split once, in notebook 02, into three parts stratified by source and label (`random_state=42`). Each part has one role, so no score is ever evaluated on data that was used to produce it (blending):

| Split | Share | Emails | Role |
|---|---|---|---|
| **A** | 60% | 49,491 | Train the base models: Naive Bayes (notebook 02) and DistilBERT (notebook 03) |
| **B** | 20% | 16,497 | Train the fusion model and choose the thresholds (notebook 04) |
| **C** | 20% | 16,498 | Final test, never used for training or tuning |

The URL model is trained on a separate dataset: the official train split of the Malicious and Benign Webpages dataset (1.2M URLs), and evaluated on its test split (362k URLs).

| Notebook | Produces |
|---|---|
| `01-eda.ipynb` | Exploration of both datasets and the design decisions; EDA figures |
| `02-preprocessing-nb-url.ipynb` | Cleaned emails + A/B/C split, `nb_metadata.joblib`, `url_model.joblib`, `nb_score` / `url_score` for every email |
| `03-distilbert-body.ipynb` | `distilbert_body/`, `bert_score` for B and C |
| `04-fusion-logreg.ipynb` | `fusion_logreg.joblib`, `policy.json`, `model_comparison_C.csv`, `demo_inbox.json` |

## 5. Runtime: one request through the web app

```
Browser (static/js)                 Flask (app.py)                       Engine (firewall/engine.py)
───────────────────                 ──────────────                       ───────────────────────────
POST /api/analyze  ───────────────▶ validate JSON
{sender, subject, body}             · body required, ≤ 20,000 chars
                                    · sender ≤ 500, subject ≤ 1,000
                                    acquire ANALYZE_LOCK ──────────────▶ analyze(sender, subject, body)
                                                                         1. extract links from raw body
                                                                         2. nb_score   (metadata doc)
                                                                         3. bert_score (cleaned body)
                                                                         4. url_score  (max over links)
                                                                         5. fusion features → fusion_score
                                                                         6. action from t_low / t_high
                                    add elapsed_ms, t_low, t_high ◀───── 7. scores, urls, action, reasons
render result panel ◀────────────── JSON response
```

Design choices in the application:

- **Models are loaded once** when `app.py` starts (`FIREWALL = PhishingFirewall()`); the Flask debug reloader is off so they are not loaded twice.
- **One analysis at a time**: the development server is multi-threaded, so a lock protects the shared models.
- **DistilBERT runs on CPU** in evaluation mode under `torch.no_grad()`.
- **The live inbox never uses stored scores**: `/api/demo-inbox` sends only the email text, and every score is recomputed through `/api/analyze`.
- **Email text is escaped** before it is inserted in the page, so a malicious email cannot inject HTML or scripts into the demo.
- **Validation errors** are returned as JSON `{"error": "..."}` with HTTP 400 (bad input) or 413 (body too long).

## 6. Parity with Kaggle

[`tests/check_parity.py`](../tests/check_parity.py) runs the local engine on the 40 demo emails and compares the result with the scores computed on Kaggle. Result: 40/40 matching actions, maximum fusion-score difference about 6e-4. The small differences come from DistilBERT running in FP16 on a Kaggle GPU versus FP32 on a local CPU.

## 7. File map

| Concern | Files |
|---|---|
| Prediction engine | `firewall/engine.py`, `firewall/__init__.py` |
| Web backend (routes, validation, API) | `app.py` |
| Web frontend | `templates/*.html`, `static/css/style.css`, `static/js/*.js` |
| Trained models and policy | `models/` |
| Demo data and results table | `data/` |
| Report figures (served on the Performance page) | `figures/` |
| Training and evaluation | `notebooks/01-…` to `04-…` |
| Parity test | `tests/check_parity.py` |
