# Trained models

All models were trained on Kaggle by the four notebooks in [`../notebooks/`](../notebooks/) and are loaded once, at start-up, by [`../firewall/engine.py`](../firewall/engine.py).

| File | Size | Produced by | What it is | Used for |
|---|---|---|---|---|
| `nb_metadata.joblib` | 2.5 MB | notebook 02 | scikit-learn `Pipeline`: `CountVectorizer` (unigrams + bigrams, `min_df=2`) + `MultinomialNB` (alpha tuned by 5-fold CV) | Vector 1: phishing probability from subject, sender domain/TLD and number of links (`nb_score`) |
| `url_model.joblib` | 40 MB | notebook 02 | scikit-learn `Pipeline`: `HashingVectorizer` (char_wb 3–5-grams, 2²⁰ features) + `ComplementNB` (alpha 0.1) | Vector 3: malicious probability of each link; the email gets its most dangerous link (`url_score`) |
| `distilbert_body/` | 256 MB | notebook 03 | Fine-tuned `distilbert-base-uncased` for 2-class sequence classification (0 = Legitimate, 1 = Phishing) | Vector 2: phishing probability of the cleaned body (`bert_score`) |
| `fusion_logreg.joblib` | 5 KB | notebook 04 | scikit-learn `Pipeline`: `StandardScaler` + `LogisticRegressionCV` on 4 features | Fusion of the three vectors (`fusion_score`) |
| `policy.json` | < 1 KB | notebook 04 | Decision thresholds and fusion settings | Deliver / Quarantine / Block decision |

## `distilbert_body/` contents

| File | Size | In the repository? |
|---|---|---|
| `config.json` | < 1 KB | yes |
| `tokenizer.json` | 0.7 MB | yes |
| `tokenizer_config.json` | < 1 KB | yes |
| `model.safetensors` | ~255 MB | **no** (see below) |

### The large weights file `model.safetensors`

`model.safetensors` (~255 MB) is **not stored in the repository**, because GitHub rejects files larger than 100 MB. It comes from the **Output of Kaggle notebook 03** (`03_DistilBERT_body`), folder `models/distilbert_body/`.

Download link: https://github.com/chafiesfgit/anti-phishing-firewall/releases/download/v1.0/model.safetensors

After downloading, place it here:

```
models/distilbert_body/model.safetensors
```

Without this file the web app and the parity test cannot start (DistilBERT fails to load).

Base model: `distilbert-base-uncased` from the Hugging Face Hub, revision `12040accade4e8a0f71eabdb258fecc2e7e948be` (recorded by Kaggle when notebook 03 downloaded it).

## `policy.json`

```json
{
  "t_low": 0.12,
  "t_high": 0.92,
  "features": ["nb_logit", "bert_logit", "url_logit", "has_url"],
  "eps": 1e-06,
  "target_block_precision": 0.998,
  "target_miss_rate": 0.003
}
```

| Key | Meaning |
|---|---|
| `t_low` | Below this fused score the email is **delivered** |
| `t_high` | From this fused score the email is **blocked**; in between it is **quarantined** |
| `features` | Column order expected by the fusion model |
| `eps` | Clipping value used before converting probabilities to log-odds |
| `target_block_precision` | Target used on split B to choose `t_high` (≥ 99.8% of blocked emails are phishing) |
| `target_miss_rate` | Target used on split B to choose `t_low` (≤ 0.3% of phishing emails delivered) |

## Version requirements

The `.joblib` files are Python pickles. They must be loaded with the same library versions as on Kaggle, pinned in [`../requirements.txt`](../requirements.txt):

- Python 3.13
- scikit-learn 1.6.1
- transformers 5.20.2 (the version recorded in `distilbert_body/config.json`)
- torch 2.11.0 (CPU build locally; Kaggle used the CUDA build)
