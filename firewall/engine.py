"""Prediction engine of the Multi-Vector Anti-Phishing Firewall.

The firewall looks at an email through three independent "vectors", each one a
model trained in the Kaggle notebooks:

1. **Metadata vector** - Multinomial Naive Bayes (``nb_metadata.joblib``) on a
   short text built from the subject, the sender domain and the number of links.
2. **Body vector** - fine-tuned DistilBERT (``distilbert_body/``) on the cleaned
   body text.
3. **URL vector** - Complement Naive Bayes on character n-grams
   (``url_model.joblib``) applied to every link found in the body. The email gets
   the score of its most dangerous link.

The three probabilities are converted to log-odds and combined by a Logistic
Regression (``fusion_logreg.joblib``). The fused probability is then mapped to
an action with the two thresholds stored in ``policy.json``:

* ``fusion_score >= t_high``          -> **Block**
* ``t_low <= fusion_score < t_high``  -> **Quarantine** (human review)
* ``fusion_score < t_low``            -> **Deliver**

IMPORTANT: every preprocessing function below is an exact copy of the training
notebooks (02-preprocessing-nb-url and 04-fusion-logreg). Changing any of them,
even slightly, would feed the models data they were not trained on.
"""

import json
import re
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

# ──────────────────────────────────────────────────────────────────────────────
# Paths
# ──────────────────────────────────────────────────────────────────────────────
# engine.py lives in <project>/firewall/, so the project root is two levels up.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = PROJECT_ROOT / "models"

# A single vector is described as "high" in the explanations above this value.
HIGH_SCORE = 0.5

# DistilBERT accepts at most 512 tokens (same limit as in training).
MAX_LEN = 512

# ──────────────────────────────────────────────────────────────────────────────
# Preprocessing - verbatim copy of the training notebooks
# ──────────────────────────────────────────────────────────────────────────────
# Links: "http(s)://..." or "www...." up to the next space, quote or angle bracket.
URL_PATTERN        = re.compile(r'(https?://[^\s<>"\']+|www\.[^\s<>"\']+)', re.IGNORECASE)
# Anything that looks like an e-mail address.
EMAIL_ADDR_PATTERN = re.compile(r'\S+@\S+')
# Words left by the Enron mail servers; removed so the model cannot "cheat" on them.
ARTIFACT_PATTERN   = re.compile(r'\b(enron|ect|hou)\b')


def clean_body(text):
    """Normalize an email body for DistilBERT.

    Lower-cases the text, replaces links by ``urltoken`` and e-mail addresses by
    ``emailtoken``, removes Enron artifacts and collapses repeated whitespace.
    """
    text = str(text).lower()
    text = URL_PATTERN.sub(' urltoken ', text)
    text = EMAIL_ADDR_PATTERN.sub(' emailtoken ', text)
    text = ARTIFACT_PATTERN.sub(' ', text)
    return re.sub(r'\s+', ' ', text).strip()


def sender_domain(sender):
    """Return the domain of a sender address (e.g. ``'paypal.com'``), or ``'unknown'``."""
    if sender is None or (isinstance(sender, float) and np.isnan(sender)) or str(sender).strip() == '':
        return 'unknown'
    match = re.search(r'@([\w.-]+)', str(sender))
    return match.group(1).lower().strip('.') if match else 'unknown'


def url_count_bucket(n):
    """Group the number of links into 4 categories: none / few / several / many."""
    if n == 0: return 'none'
    if n <= 2: return 'few'
    if n <= 5: return 'several'
    return 'many'


def build_metadata_doc(sender, subject, url_count):
    """Turn the headers of an email into the short text document read by Naive Bayes.

    Example: ``"verify your account senderdomain_paypa1_com sendertld_com
    hassender_yes urlcount_few"``.
    """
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
    """Lower-case a URL and remove its scheme (http/https) and ``www.`` prefix."""
    url = str(url).lower().strip()
    url = re.sub(r'^https?://', '', url)
    return re.sub(r'^www\.', '', url)


def to_logit(p, eps):
    """Convert probabilities to log-odds ``log(p / (1 - p))`` after clipping to [eps, 1 - eps]."""
    p = np.clip(np.asarray(p, dtype=float), eps, 1 - eps)
    return np.log(p / (1 - p))


# ──────────────────────────────────────────────────────────────────────────────
# Engine
# ──────────────────────────────────────────────────────────────────────────────
class PhishingFirewall:
    """Load every model once and analyze emails on demand.

    Loading takes a few seconds (DistilBERT is ~270 MB), so create one instance
    at application start-up and reuse it for every email.

    Parameters
    ----------
    models_dir : str or Path, optional
        Folder containing the trained models and ``policy.json``.
        Defaults to ``<project root>/models``.
    """

    def __init__(self, models_dir=MODELS_DIR):
        models_dir = Path(models_dir)

        # ── Decision policy (thresholds chosen in notebook 04) ──
        with open(models_dir / "policy.json", encoding="utf-8") as f:
            policy = json.load(f)
        self.t_low = float(policy["t_low"])
        self.t_high = float(policy["t_high"])
        self.eps = float(policy["eps"])
        self.features = list(policy["features"])   # column order expected by the fusion model

        # ── scikit-learn pipelines (vectorizer + classifier in one object) ──
        self.nb_model = joblib.load(models_dir / "nb_metadata.joblib")
        self.url_model = joblib.load(models_dir / "url_model.joblib")
        self.fusion_model = joblib.load(models_dir / "fusion_logreg.joblib")

        # ── DistilBERT on CPU, in evaluation mode (dropout off) ──
        bert_dir = models_dir / "distilbert_body"
        self.device = torch.device("cpu")
        self.tokenizer = AutoTokenizer.from_pretrained(bert_dir)
        self.bert_model = AutoModelForSequenceClassification.from_pretrained(bert_dir)
        self.bert_model.to(self.device)
        self.bert_model.eval()

    # ── Vector 1: metadata ───────────────────────────────────────────────────
    def _score_metadata(self, sender, subject, url_count):
        """Phishing probability from the sender, the subject and the number of links."""
        doc = build_metadata_doc(sender, subject, url_count)
        return float(self.nb_model.predict_proba([doc])[0, 1])

    # ── Vector 2: body text ──────────────────────────────────────────────────
    def _score_body(self, body):
        """Phishing probability of the cleaned body according to DistilBERT."""
        encoded = self.tokenizer(clean_body(body), truncation=True, max_length=MAX_LEN,
                                 return_tensors="pt")
        encoded = {key: tensor.to(self.device) for key, tensor in encoded.items()}
        with torch.no_grad():                       # inference only: no gradients needed
            logits = self.bert_model(**encoded).logits
        probs = torch.softmax(logits, dim=1)        # 2 classes: 0 = Legitimate, 1 = Phishing
        return float(probs[0, 1].item())

    # ── Vector 3: links ──────────────────────────────────────────────────────
    def _score_urls(self, urls):
        """Score every link; the email gets the score of its most dangerous link.

        Returns
        -------
        (float, list of dict)
            The maximum score (0.0 when there is no link) and one
            ``{"url", "score"}`` entry per link, in order of appearance.
        """
        if not urls:
            return 0.0, []
        probs = self.url_model.predict_proba([normalize_url(u) for u in urls])[:, 1]
        per_url = [{"url": u, "score": float(p)} for u, p in zip(urls, probs)]
        return float(probs.max()), per_url

    # ── Fusion ───────────────────────────────────────────────────────────────
    def _fusion_features(self, nb_score, bert_score, url_score, has_url):
        """Build the 1-row feature table of the fusion model (same as notebook 04).

        ``url_logit`` is forced to 0 when the email has no link, so that a
        missing link is not mistaken for a "very safe" link.
        """
        values = {
            "nb_logit":   to_logit([nb_score], self.eps),
            "bert_logit": to_logit([bert_score], self.eps),
            "url_logit":  to_logit([url_score], self.eps) * has_url,
            "has_url":    [has_url],
        }
        return pd.DataFrame(values)[self.features]   # enforce the training column order

    def _decide(self, fusion_score):
        """Map the fused probability to Block / Quarantine / Deliver."""
        if fusion_score >= self.t_high:
            return "Block"
        if fusion_score >= self.t_low:
            return "Quarantine"
        return "Deliver"

    def _build_reasons(self, nb_score, bert_score, url_score, per_url, fusion_score, action):
        """Short, human-readable explanation of the decision."""
        reasons = []

        if nb_score >= HIGH_SCORE:
            reasons.append(f"Sender and subject look suspicious (metadata score {nb_score:.2f}).")
        else:
            reasons.append(f"Sender and subject look normal (metadata score {nb_score:.2f}).")

        if bert_score >= HIGH_SCORE:
            reasons.append(f"The body text reads like phishing (DistilBERT score {bert_score:.2f}).")
        else:
            reasons.append(f"The body text reads like a normal email (DistilBERT score {bert_score:.2f}).")

        if not per_url:
            reasons.append("The email contains no links.")
        else:
            risky = [u for u in per_url if u["score"] >= HIGH_SCORE]
            if risky:
                worst = max(risky, key=lambda u: u["score"])
                reasons.append(f"{len(risky)} of {len(per_url)} link(s) look malicious; "
                               f"worst: {worst['url']} (score {worst['score']:.2f}).")
            else:
                reasons.append(f"None of the {len(per_url)} link(s) look malicious "
                               f"(highest link score {url_score:.2f}).")

        reasons.append(f"Fused phishing probability {fusion_score:.3f} -> {action} "
                       f"(Quarantine from {self.t_low:.2f}, Block from {self.t_high:.2f}).")
        return reasons

    # ── Public API ───────────────────────────────────────────────────────────
    def analyze(self, sender: str, subject: str, body: str) -> dict:
        """Analyze one email and return the scores, the action and the reasons.

        Parameters
        ----------
        sender : str
            Raw ``From`` field, e.g. ``"Alice <alice@example.com>"``. May be empty.
        subject : str
            Subject line. Use an empty string when there is no subject.
        body : str
            Raw body text (links are extracted from it before cleaning).

        Returns
        -------
        dict
            ``nb_score``, ``bert_score``, ``url_score`` (floats in [0, 1]),
            ``has_url`` (0/1), ``url_count`` (int), ``urls`` (list of
            ``{"url", "score"}``), ``fusion_score`` (float), ``action``
            (``"Block"``, ``"Quarantine"`` or ``"Deliver"``) and ``reasons``
            (list of str).
        """
        body = body or ""

        # 1. Links found in the RAW body (before cleaning replaces them by tokens).
        urls = URL_PATTERN.findall(body)
        url_count = len(urls)
        has_url = 1 if url_count > 0 else 0

        # 2-4. The three independent vectors.
        nb_score = self._score_metadata(sender, subject, url_count)
        bert_score = self._score_body(body)
        url_score, per_url = self._score_urls(urls)

        # 5. Fusion of the three scores.
        features = self._fusion_features(nb_score, bert_score, url_score, has_url)
        fusion_score = float(self.fusion_model.predict_proba(features)[0, 1])

        # 6. Decision policy.
        action = self._decide(fusion_score)

        # 7. Result (plain Python types, ready to be sent as JSON).
        return {
            "nb_score": nb_score,
            "bert_score": bert_score,
            "url_score": url_score,
            "has_url": has_url,
            "url_count": url_count,
            "urls": per_url,
            "fusion_score": fusion_score,
            "action": action,
            "reasons": self._build_reasons(nb_score, bert_score, url_score, per_url,
                                           fusion_score, action),
        }
