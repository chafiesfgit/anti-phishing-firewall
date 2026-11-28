# Speaker script — Multi-Vector Anti-Phishing Firewall

18 slides · target total **18 minutes** (plus the live demo, about 2–3 minutes, on slide 15).

| # | Slide | Time |
|---|---|---|
| 1 | Title | 0.5 min |
| 2 | Phishing attacks people, not machines | 1 min |
| 3 | Project 18 — the objective | 0.75 min |
| 4 | Our solution: a multi-agent firewall | 1.25 min |
| 5 | The data in numbers | 0.75 min |
| 6 | What the data revealed | 1.25 min |
| 7 | Preprocessing and the A/B/C split | 1 min |
| 8 | Agent 1 — Naive Bayes on headers & metadata | 1 min |
| 9 | Agent 2 — DistilBERT reads the body in context | 1.25 min |
| 10 | Agent 3 — URL model and the cost of real time | 1 min |
| 11 | Decision agent — Logistic Regression fusion | 1 min |
| 12 | Decision policy — two thresholds | 1.25 min |
| 13 | Results on 16,498 unseen emails | 1.25 min |
| 14 | Error analysis — what slips through | 1 min |
| 15 | The web application | 1 min |
| 16 | Engineering quality | 0.75 min |
| 17 | Limitations and future work | 1 min |
| 18 | Conclusion | 1 min |

---

## Slide 1 — Title  (0.5 min)

Good morning. We are Sifi Ahmed Chafie and Badachi Sohaib, and we present Project 18, the Multi-Vector Anti-Phishing Firewall. The idea is simple: every incoming email is checked by several independent detectors, and the firewall decides to deliver it, put it in quarantine, or block it. These three colors, green, orange and red, will follow us through the whole presentation. At the end we will show the system working live.

## Slide 2 — Phishing attacks people, not machines  (1 min)

Phishing is social engineering: instead of breaking a system, the attacker manipulates a person. Look at this email: it imitates PayPal, threatens to close the account within 24 hours, and pushes the reader to click a link and type a password. It uses three levers: urgency, fear, and trust in a known brand. Antivirus software does not see this, because there is no virus: the danger is the message itself. But the email gives us three independent clues: the headers, the body and the links. That is the starting point of our project.

## Slide 3 — Project 18 — the objective  (0.75 min)

The course brief gives us one objective: analyse incoming emails in real time to block social-engineering attempts. It also fixes the techniques: Naive Bayes for the headers and metadata, a Transformer for urgency and manipulative language in the body, and Logistic Regression for automatic quarantine. The brief asks for a multi-agent architecture, and three deliverables: a technical report, documented source code and a demonstration. Everything you will see today follows this brief.

## Slide 4 — Our solution: a multi-agent firewall  (1.25 min)

Here is the whole system in one picture. The incoming email is given to three detection agents at the same time. The first reads the headers and metadata with Naive Bayes, the second reads the body with DistilBERT, and the third scores the links. Each agent returns one probability. The decision agent, a Logistic Regression, fuses the three probabilities and applies two thresholds: below 0.12 the email is delivered, above 0.92 it is blocked, and in between it goes to quarantine for a human to review.

## Slide 5 — The data in numbers  (0.75 min)

We used the two datasets of the brief, both from Kaggle. The Phishing Email Dataset gathers six public email corpora, 82,486 emails in total, almost balanced between malicious and legitimate. The webpages dataset has 1.56 million pages, and only 2.3 percent are malicious, so it is very imbalanced. One important detail: in the email dataset, label 1 means malicious email, which includes spam as well as phishing.

## Slide 6 — What the data revealed  (1.25 min)

The exploration changed our design. First, two corpora, Enron and Ling, have no headers at all: forty percent of the emails have no sender, so the metadata model must handle 'unknown'. Second, two corpora contain only phishing, so a model could learn the style of a corpus instead of phishing: we evaluate every model per source. Third, we found corpus artifacts like 'enron', 'ect' and 'hou', which we remove. Finally, the chart shows that urgency words like 'urgent' or 'click' are more frequent in phishing, but each one appears in few emails: keywords alone are weak, which motivates a Transformer.

## Slide 7 — Preprocessing and the A/B/C split  (1 min)

Before training, we clean the body: links become the token 'urltoken', addresses become 'emailtoken', and Enron artifacts are removed. The date is excluded, because each corpus covers a different period and the date would reveal the source. Then we split the emails once, stratified by source and label. Split A, sixty percent, trains the base models. Split B trains the fusion and chooses the thresholds. Split C is the final exam: it is never used before the final evaluation, so there is no leakage.

## Slide 8 — Agent 1 — Naive Bayes on headers & metadata  (1 min)

The first agent turns the headers into a short text: the subject, plus tokens for the sender domain, the top-level domain, whether a sender exists, and how many links the email has. A Multinomial Naive Bayes learns which tokens are typical of phishing. It is fast and reaches an F1 of 0.955 on the test split, with 765 errors. But it depends on the headers: on Ling, which has no headers, it finds only 71 percent of the phishing emails. One vector is not enough.

## Slide 9 — Agent 2 — DistilBERT reads the body in context  (1.25 min)

The second agent reads the body with DistilBERT, a smaller and faster version of BERT obtained by knowledge distillation. Thanks to attention, it reads each word in context: 'verify your account immediately' and 'I will verify the figures tomorrow' share a word but not a meaning. We fine-tuned it for two epochs on 47,016 emails, on a free Tesla T4 GPU on Kaggle, in about 21 minutes. It is by far the strongest single vector: F1 0.993 and only 114 errors, and it raises Ling from 71 to 94.5 percent.

## Slide 10 — Agent 3 — URL model and the cost of real time  (1 min)

The third agent scores links. When an email arrives we only have the URL text: we cannot visit every page. So Model A uses character n-grams of the URL with Complement Naive Bayes. As a reference, Model B uses all page features, like obfuscated JavaScript and HTTPS, but needs to visit the page. The chart shows the gap: ROC-AUC 0.943 against 0.999, and PR-AUC 0.634 against 0.988. That gap is the cost of real time. And on email links, Model A transfers poorly, because web pages and email links are different populations.

## Slide 11 — Decision agent — Logistic Regression fusion  (1 min)

The decision agent combines the three scores. Probabilities like 0.99999 are squashed against 1, so we convert each one to log-odds, which is the natural scale for Logistic Regression. The URL feature is set to zero when there is no link, and we add a has-link indicator. The model is trained on split B, on scores the base models never saw during training. The learned weights tell a clear story: it trusts DistilBERT most, then Naive Bayes, and almost ignores the weak URL vector. Nobody told it that: it learned it from the data.

## Slide 12 — Decision policy — two thresholds  (1.25 min)

The fused probability goes on this scale. We chose the two thresholds on split B, with out-of-fold scores, and never looked at C. The high threshold, 0.92, is the lowest value where at least 99.8 percent of blocked emails are really phishing. The low threshold, 0.12, keeps missed attacks under 0.3 percent. On the test split: 98.65 percent of phishing is blocked, only 17 attacks reach the inbox, only 17 legitimate emails are blocked, and just 1.24 percent of the traffic needs a human. With a single 0.5 threshold we would miss 36 attacks and wrongly reject 54 legitimate emails.

## Slide 13 — Results on 16,498 unseen emails  (1.25 min)

Here is the final exam, on split C. Each vector alone, then the fusion. The URL model alone is weak, because emails without links get a score of zero. Naive Bayes makes 765 errors, DistilBERT 114, and the fusion only 90: 21 percent fewer than our best single model. The ROC curves on the right confirm it. The fusion also fixes the source bias: on Ling, the phishing recall goes from 71.4 percent with Naive Bayes to 94.5 with DistilBERT and 97.8 after fusion.

## Slide 14 — Error analysis — what slips through  (1 min)

We looked at every mistake on the test split. The 17 attacks that reached the inbox are mostly polite commercial messages: a hotel advertisement, a virtual conference, an MBA seminar. There is no urgency and no threat, so all three vectors were fooled together. They are spam more than social engineering. On the other side, many of the 17 blocked legitimate emails look exactly like spam, for example 'Double Your Sales'. These are probably labelling errors in the dataset rather than errors of the firewall.

## Slide 15 — The web application  (1 min)

Everything is packaged in a Flask web application with three pages. On the Analyze page, you paste an email and see the verdict, the three agent scores, the policy scale and the reasons. The Live inbox replays forty unseen emails: each one is analysed live and lands in the right folder. The Performance page shows the results and the figures. Now let us show it live.

## Slide 16 — Engineering quality  (0.75 min)

We wanted the demo to be trustworthy, not just pretty. A parity test runs our local engine on the forty demo emails and compares it with the Kaggle scores: forty out of forty identical decisions, with a maximum difference of 0.00063. It analyses one email in about 285 milliseconds on a laptop CPU. The API validates every input and the interface escapes all email text, so a malicious email cannot inject code into the page. Finally, the code, the four notebooks and the documentation are organised in a version-controlled repository.

## Slide 17 — Limitations and future work  (1 min)

We want to be honest about the limits. Some corpora are entirely phishing and some labels look wrong, so part of the high scores may come from differences between corpora. The emails are old, from the 2000s, and attacks have changed since. The URL model suffers from domain shift, and DistilBERT reads only the first 512 tokens of English text. Next steps: train the link agent on real email links, evaluate on recent and carefully labelled phishing, analyse HTML, attachments and authentication headers, and deploy with monitoring.

## Slide 18 — Conclusion  (1 min)

To conclude: we built a multi-agent firewall where three agents look at three different parts of an email, and a decision agent fuses them. On sixteen thousand unseen emails it makes only 90 errors, fewer than any single model, and it fixes the bias of the metadata model. It blocks 98.65 percent of malicious emails and sends only 1.24 percent to a human. And it runs live, reproducing the training results exactly. Thank you for your attention; we are happy to take your questions.

---

## Likely questions and answers

**Why DistilBERT and not BERT or a larger model?**

A firewall must analyse every email in real time. DistilBERT keeps most of BERT's language understanding while being about 40% smaller and 60% faster (Sanh et al.). It already reaches F1 0.993 with 114 errors, and it runs in about 285 ms per email on a laptop CPU.

**Why Logistic Regression for the fusion?**

The brief asks for it, and it fits the task: it learns one weight per vector, its weights are interpretable (DistilBERT +4.76, Naive Bayes +2.67, URL +0.13), and it outputs a probability that the policy can threshold. With only four features, a more complex model is not needed.

**How did you avoid data leakage?**

Three splits with one role each: A trains the base models, B trains the fusion and chooses the thresholds, C is only used for the final evaluation. The split is stratified by source and label and saved once for all notebooks. There are no duplicate emails, the date is excluded, and the thresholds use out-of-fold scores on B.

**Why two thresholds instead of one?**

Blocking a legitimate email and delivering an attack are both costly. Two thresholds let confident cases be decided automatically and send only the uncertain ones (1.24%) to a human. Compared with one 0.5 threshold, missed attacks go from 36 to 17 and wrongly rejected emails from 54 to 17.

**Why is the URL model so weak on emails?**

Domain shift: it is trained on crawled web pages, but applied to links found in emails. Enron and Ling have no links at all, and an email without links gets a score of 0. On webpages it is decent (ROC-AUC 0.943). The fusion learned to give it a small weight.

**Why not use the page features that work so well (Model B)?**

They require visiting the page or querying WHOIS, which is too slow and risky for every incoming link. Model B (ROC-AUC 0.999) measures what real time costs us; it could be used later, for example when a user clicks a link.

**Are your results too good to be true?**

Part of the performance may come from differences between corpora (source bias), and some labels look wrong. That is why we evaluated per source, removed corpus artifacts and excluded the date. The results hold on every source after fusion (recall ≥ 97.8%), but the real test would be recent emails from a real mailbox.

**What does label 1 mean exactly?**

Malicious email in a broad sense: phishing and spam. The Naive Bayes tokens show typical spam vocabulary on the positive side, and the missed attacks are mostly commercial spam.

**Is it really real time?**

Yes for one email at a time: about 285 ms on a laptop CPU, with the models loaded once at start-up. The link model only reads the URL text, no network access is needed.

**Where is the multi-agent architecture in the code?**

Each detection agent is an independent component of the engine with its own input, preprocessing and model, and it only communicates a probability to the decision agent (fusion + policy). They share no state and could run in parallel; in the current code they are called one after the other.
