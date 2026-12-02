# Multi-Vector Anti-Phishing Firewall

**Data Mining module — Project 18**

**Authors:** Sifi Ahmed Chafie, Badachi Sohaib

A firewall that analyzes incoming emails in real time and blocks social-engineering attempts. Three independent detectors look at the **headers**, the **body** and the **links** of each email; a Logistic Regression fuses their scores and a decision policy delivers, quarantines or blocks the email. A Flask web interface shows the firewall working live.

## Architecture

```mermaid
flowchart TD
    E["Incoming email<br/>sender · subject · body"]
    E --> V1["Headers & metadata<br/>Multinomial Naive Bayes"]
    E --> V2["Body language<br/>fine-tuned DistilBERT"]
    E --> V3["Links<br/>Complement Naive Bayes<br/>on URL character n-grams"]
    V1 -- nb_score --> F["Fusion<br/>Logistic Regression on log-odds"]
    V2 -- bert_score --> F
    V3 -- url_score --> F
    F -- "fusion_score < 0.12" --> D["Deliver"]
    F -- "0.12 – 0.92" --> Q["Quarantine"]
    F -- "≥ 0.92" --> B["Block"]
```

| Vector | Input | Model |
|---|---|---|
| Headers & metadata | Subject, sender domain and TLD, presence of a sender, number of links | `CountVectorizer` (1–2-grams) + Multinomial Naive Bayes |
| Body language | Cleaned body (links → `urltoken`, addresses → `emailtoken`), first 512 tokens | `distilbert-base-uncased` fine-tuned for 2 classes |
| Links | Every link in the body (scheme and `www.` removed); the email gets its most dangerous link | Hashed character 3–5-grams + Complement Naive Bayes |

The three vectors run in parallel on the same email. Details: [docs/architecture.md](docs/architecture.md).

## Datasets

| Dataset | Content | Use |
|---|---|---|
| [Phishing Email Dataset](https://www.kaggle.com/datasets/naserabdullahalam/phishing-email-dataset) (Kaggle, naserabdullahalam) | 82,486 emails from 6 corpora: CEAS_08, Enron, Ling, Nazario, Nigerian_Fraud, SpamAssasin | Metadata model, DistilBERT, fusion |
| [Malicious and Benign Webpages](https://www.kaggle.com/datasets/aksingh2411/dataset-of-malicious-and-benign-webpages) (Kaggle, aksingh2411) | 1.56M web pages (≈2.3% malicious) | URL model |

In the email dataset, **label 1 means malicious email (phishing + spam)**, not phishing only: the Naive Bayes analysis shows spam vocabulary on the positive side.

## Methodology

- **A/B/C split (blending).** The emails are split once into A 60% / B 20% / C 20%, stratified by source and label. The base models are trained on A, the fusion model and the thresholds are fitted on B, and C (16,498 emails) is the final test, never used for training or tuning.
- **Fusion features.** Each probability is converted to log-odds, `log(p / (1 − p))`, so very confident scores stay distinguishable. The URL log-odds are set to 0 when the email has no link, and a `has_url` indicator is added.
- **Decision thresholds.** Chosen on B with out-of-fold fusion scores: `t_high` is the lowest threshold where ≥ 99.8% of blocked emails are phishing, `t_low` the highest threshold where ≤ 0.3% of phishing emails are delivered.
- **Real-time constraint.** The URL model reads only the URL text, available when the email arrives; page features that require visiting the page are used only in an offline comparison.

## Results (split C, 16,498 unseen emails)

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC | PR-AUC | Errors |
|---|---|---|---|---|---|---|---|
| Naive Bayes (metadata) | 95.36% | 96.62% | 94.38% | 95.49% | 99.16% | 99.19% | 765 |
| DistilBERT (body) | 99.31% | 99.40% | 99.27% | 99.34% | 99.95% | 99.95% | 114 |
| URL model (links) | 49.07% | 80.28% | 2.70% | 5.23% | 54.92% | 60.19% | 8,403 |
| **Fusion — Logistic Regression** | **99.45%** | **99.37%** | **99.58%** | **99.48%** | **99.96%** | **99.96%** | **90** |

Threshold 0.5, source: [data/model_comparison_C.csv](data/model_comparison_C.csv). The fusion makes 90 errors, against 114 for DistilBERT alone and 765 for Naive Bayes alone.

**Decision policy** (`t_low = 0.12`, `t_high = 0.92`):

| Result on split C | Value |
|---|---|
| Phishing blocked | 98.65% |
| Attacks delivered | 17 (0.20%) |
| Legitimate emails delivered | 98.46% |
| Legitimate emails blocked | 17 (0.21%) |
| Quarantine load | 1.24% of all emails |

![Single models vs fusion on split C](figures/fusion_vs_single_models.png)

![Fused probability on split C with the two thresholds](figures/decision_policy.png)

## Key findings

- **Source bias.** Nazario and Nigerian_Fraud contain only phishing, and header metadata exists in only 4 of the 6 sources. Naive Bayes alone recalls 87.4% of phishing on Enron and 71.4% on Ling; after fusion, phishing recall is at least 97.8% on every source. Corpus artifacts (`enron`, `ect`, `hou`) are removed before training.
- **The fusion relies on the strongest vectors.** Learned weights: DistilBERT +4.76, Naive Bayes +2.67, URL +0.13, has_url −0.18.
- **URL model: domain shift and the cost of real time.** On webpage URLs, the URL-text-only model (Model A) reaches ROC-AUC 0.943, while an offline model with all page features (Model B) reaches 0.999 (PR-AUC 0.634 vs 0.988). Transfer to email links is weak (mean URL score 0.061 for phishing vs 0.025 for legitimate emails).
- **A hand-written test confirms it.** A PayPal-style phishing email with the link `http://paypa1-login.com/verify` gets a URL score of only 0.0002, but it is still **blocked** (fusion score 0.9996) because the metadata and body vectors both score it near 1.
- **Label noise.** Several "legitimate" emails that the firewall blocks look like spam ("Double Your Sales", "Over 250 Items On Sale"). Missed attacks are mostly polite commercial spam without urgency or threats.

![Weights learned by the fusion model](figures/fusion_weights.png)

## Repository structure

```
app.py              Flask web application (pages + JSON API)
firewall/           Prediction engine: preprocessing, 3 vectors, fusion, policy
templates/ static/  Web interface (HTML, CSS, JavaScript)
tests/              Parity test against the Kaggle scores
notebooks/          01 EDA → 02 preprocessing + Naive Bayes + URL model → 03 DistilBERT → 04 fusion
models/             Trained models and decision policy
data/               Demo inbox (40 unseen emails) and results table
figures/            Report figures
docs/               Documentation
deliverables/       Technical report (LaTeX + PDF), presentation and pitch deck
```

| Document | Content |
|---|---|
| [docs/architecture.md](docs/architecture.md) | System design, data flow, training pipeline, file map |
| [docs/project-structure.md](docs/project-structure.md) | What each folder and file is for |
| [docs/how-to-run.md](docs/how-to-run.md) | Windows commands to run the parity test and the web app |
| [docs/development-log.md](docs/development-log.md) | Development history by phase: goals, decisions and results |
| [models/README.md](models/README.md) | Each model file, its origin and the version requirements |
| [data/README.md](data/README.md) | Origin and format of the data files |
| [deliverables/README.md](deliverables/README.md) | Technical report, pitch deck and technical presentation |

## Quick start

Requirements: Python 3.13 (the saved models need scikit-learn 1.6.1, which does not support newer Python versions).

```powershell
git clone https://github.com/chafiesfgit/anti-phishing-firewall.git phishing-firewall
cd phishing-firewall
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Invoke-WebRequest https://github.com/chafiesfgit/anti-phishing-firewall/releases/download/v1.0/model.safetensors -OutFile models\distilbert_body\model.safetensors
.\.venv\Scripts\python.exe tests\check_parity.py     # expected: Matching actions: 40 / 40
.\.venv\Scripts\python.exe app.py                    # then open http://127.0.0.1:5000
```

Full step-by-step guide: [docs/how-to-run.md](docs/how-to-run.md).

The web interface has three pages: **Analyze** (score one email and see why), **Live inbox** (the 40 demo emails analyzed live and sorted into Inbox / Quarantine / Blocked) and **Performance** (architecture, results and figures).

### Model download

The DistilBERT weights file `models/distilbert_body/model.safetensors` (~255 MB) is **not stored in the repository** (GitHub rejects files over 100 MB). It comes from the output of Kaggle notebook 03 and must be placed in `models/distilbert_body/` before running the app.

Download link: https://github.com/chafiesfgit/anti-phishing-firewall/releases/download/v1.0/model.safetensors

All other model files are included; see [models/README.md](models/README.md).

## Limitations and future work

- **URL vector.** Trained on crawled webpages, it transfers poorly to email links. Training on links extracted from real phishing emails would make it useful.
- **Dataset.** Label 1 mixes phishing and spam, some labels look wrong, and the corpora are older public collections (e.g. Enron, CEAS 2008). Evaluation on recent, carefully labeled phishing emails is needed.
- **Body length.** DistilBERT reads the first 512 tokens; 22.8% of the bodies are longer and are truncated.
- **Language and content.** English text only; HTML structure, attachments and full headers (e.g. authentication results) are not used.
- **Deployment.** The web app is a demonstration on Flask's development server, CPU only (≈ 0.3 s per email), with no authentication.

![Class balance and composition of the email dataset](figures/email_class_distribution.png)
