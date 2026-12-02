# Professional Q&A — Multi-Vector Anti-Phishing Firewall

Questions a client or investor is likely to ask after the pitch, with short, honest answers. Every number comes from the project (notebooks, `data/model_comparison_C.csv`, the report, `tests/check_parity.py`).

**Tags:** **[DONE]** = built and measured in the project. **[PLAN]** = not built yet; this is what we would do. **[ESTIMATE]** = derived by calculation, not measured.

How to answer: say the short answer first, then one number, then stop. If you don't know, say "we have not measured that yet" and say how you would measure it.

---

## Integration and deployment

### 1. Can it work with Gmail, Outlook or our own company mail server?
**[PLAN]** Not yet. **[DONE]** Today the firewall runs as a web application with a JSON API: you send it the sender, the subject and the body, and it returns the three scores, the combined score, the action and the reasons. To connect it to real mail, it would sit where the mail enters the company, before the mail server. For an on-premise server that could be a filter plug-in, and for cloud mailboxes (Microsoft 365, Google Workspace) the providers' integration APIs. We have tested none of these yet: that is step 1 of our roadmap.

### 2. What happens if the firewall crashes or slows down? Do emails get lost?
**[PLAN]** The prototype has no logic for this today. In a real deployment, the client would choose between two policies: deliver the email with a warning when the firewall is unavailable, or hold it until the firewall is back. A queue between the mail server and the firewall would make sure no email is dropped. We would agree on this policy with the client's IT team before a pilot.

### 3. What do we need to install, and what will it cost?
**[DONE]** It runs on a normal CPU, with no GPU: about 285 ms per email on a laptop. The models take about 300 MB on disk (DistilBERT about 255 MB, the link model about 42 MB, the metadata model about 2.6 MB), and the software is built on open-source libraries (scikit-learn, PyTorch, Hugging Face Transformers, Flask). Training the language model took 20.6 minutes on a free Kaggle Tesla T4 GPU. We have not measured memory use or a cloud bill, so we cannot give a cost figure yet. Before any commercial use, the licences of the training datasets would also need to be checked.

### 4. How fast is it, and can it handle our volume?
**[DONE]** About 285 ms per email on a laptop CPU (parity test), and about 300 ms in the live inbox run. **[ESTIMATE]** One process working non-stop: 3,600 s ÷ 0.285 s ≈ 12,600 emails per hour, about 300,000 per day. Real numbers would be lower because of mail-server overhead and traffic peaks. Today the app analyses one email at a time. **[PLAN]** To scale, we would run several worker processes or machines, each loading the models once. We have not done a load test yet.

---

## Quality, errors and trust

### 5. How many legitimate emails will it block by mistake, and who checks the quarantine?
**[DONE]** On 16,498 unseen emails, 17 of 7,920 legitimate emails were blocked (0.21%), and 105 (1.33%) went to quarantine. When the firewall blocks, it is right 99.80% of the time. Several of the "legitimate" emails it blocked look like spam ("Double Your Sales"), so some of them are probably labelling errors in the dataset. For each email the interface shows the three detector scores and the reasons in plain words, which helps a reviewer decide quickly. **[PLAN]** Who reviews the quarantine is the client's choice: usually the IT or security team.

### 6. Can we make it stricter or more relaxed?
**[DONE]** Yes. The two thresholds (0.12 and 0.92) are stored in a configuration file, `models/policy.json`, and read when the app starts. We chose them on separate data so that at least 99.8% of blocked emails are really malicious and at most 0.3% of attacks get through. With a single 0.5 threshold instead, 36 attacks were missed and 54 legitimate emails were rejected; with our two thresholds, 17 and 17. **[PLAN]** For a client, we would re-tune them on a labelled sample of their own email.

### 7. How do we know the demo and the numbers are real?
**[DONE]** The results come from 16,498 emails that were never used for training or for choosing the thresholds. A parity test runs the application on 40 test emails and compares it with the training environment: 40 out of 40 identical decisions, with a maximum difference of 0.00063 on the combined score. In the live inbox, every score is computed live; nothing is pre-recorded. And we deliberately kept 2 missed attacks and 2 wrong blocks among the 40 demo emails, so the demo shows the weaknesses too.

### 8. What exactly do you mean by "malicious"? Phishing or spam?
**[DONE]** In the dataset we used, label 1 means "malicious email" in a broad sense: phishing and spam together. That is why we say "malicious" and not "phishing" in our results. The 17 attacks that got through are mostly polite commercial spam (a hotel advert, a seminar), not social engineering. **[PLAN]** A product should separate phishing from spam, which needs relabelled data.

### 9. Why should we trust 98–99% figures? Isn't that too good?
**[DONE]** It is a fair question. The data comes from six public corpora, and some corpora contain only phishing, so a model could learn the style of a corpus instead of phishing. We checked results for each source separately, removed corpus artifacts (words like "enron") and excluded the date, which would reveal the source. After combining the detectors, phishing detection is at least 97.8% on every source. But the real test is recent email from a real company, which we have not done yet.

---

## Security and privacy

### 10. What about privacy? Do our emails leave the company?
**[DONE]** In the prototype, all three models are loaded from local files and the analysis runs on the machine itself: no email is sent to an outside service. The link detector reads only the text of the URL; it never opens the link. The application does not save the emails it analyses. **[Caveat]** The prototype runs on Flask's development server with no login, so it is a demonstration, not a production system. **[PLAN]** A real deployment would be on the client's own servers, with access control and a logging policy agreed with the client's data-protection officer.

### 11. What if attackers learn how it works and try to fool it?
**[DONE]** An attacker has to fool three independent detectors at once. The PayPal example shows this: the link detector was fooled (score 0.02%), but the email was still blocked. But it is not perfect: the 17 missed attacks fooled all three detectors, and the link detector does not recognise look-alike domains such as `paypa1-login.com`. **[PLAN]** We have not tested against deliberate attacks yet; we would build a test set of rewritten and disguised phishing emails, retrain the link detector on real email links, and add the authentication results from the full email headers, which we don't use today.

### 12. Phishing changes all the time. How do you keep up?
**[DONE]** The whole training process is written down in four notebooks, so retraining on new data means running them again. **[PLAN]** A feedback loop: every quarantine decision made by a person becomes new labelled data, and the models are retrained regularly on recent emails. We would also watch the score distribution over time to detect when the models start to drift.

---

## Technical choices

### 13. How does it compare with Microsoft Defender or Gmail's built-in filters?
We have not compared it with them, so we will not give numbers for those products. Our design goal is different: an extra layer focused on the language of social engineering, with a score for each detector, an explanation for every decision and a quarantine for uncertain cases, that can run on the client's own servers. **[PLAN]** The honest way to compare is a pilot where both systems see the same mail flow and we count the errors of each.

### 14. Why was the training data so old?
The course brief gave us two public, labelled Kaggle datasets, and we did not have access to a recent labelled email corpus. The email corpora are older public collections (for example Enron and CEAS 2008), so our results show performance on those emails, not a guarantee on today's attacks. That is the first risk on our list. **[PLAN]** Retrain and evaluate on recent, carefully labelled emails.

### 15. Why is the link detector so weak?
**[DONE]** It was trained on 1.56 million crawled web pages, using only the text of the URL so that it can work in real time. On web pages it does well (ROC-AUC 0.943), but email links are a different population: the average score is only 0.061 for phishing emails with links against 0.025 for legitimate ones, and many emails have no link at all. On its own it makes 8,403 errors. The decision model learned this and gives it a very small weight (+0.13), so it barely affects the result. **[PLAN]** Retrain it on links taken from real phishing emails.

### 16. Why Logistic Regression for the final decision, and not something more powerful?
**[DONE]** It only has four inputs, so a complex model is not needed. Its weights are easy to explain: language +4.76, sender and metadata +2.67, links +0.13. It outputs a probability that the two thresholds can work with. It was trained on separate data that the detectors never saw, and it cut errors from 114 (best single detector) to 90. It was also the method the course brief asked for.

### 17. Why three models instead of one big one?
**[DONE]** Each detector looks at a different part of the email, so one fooled detector does not let the attack through. Combined, they make 21% fewer errors than the best single detector (90 vs 114). On emails with no sender information (the Ling corpus), detection goes from 71.4% with the sender detector alone to 97.8% combined. And separate scores make every decision easier to explain to a reviewer.

### 18. Does it handle other languages, attachments or HTML?
**[DONE]** Not today. The language model reads English text and only the first 512 tokens; 22.8% of the email bodies are longer and get cut. HTML structure, attachments and the full headers are not analysed. **[PLAN]** These are natural extensions after the mail-server integration.

---

## Business

### 19. What is the business model, and what would you do with three more months?
We have not defined a business model: this is a working prototype, and we would first want a pilot to measure its value on real email. **[PLAN]** With three more months, roughly in this order: (1) connect it to a test mail server and log every decision; (2) collect recent, well-labelled emails, retrain all models and retrain the link detector on email links; (3) add the quarantine feedback loop, package it in containers, and run a load test and a test with disguised phishing emails. None of this is built yet.

---

## Numbers cheat-sheet

| Fact | Value | Status |
|---|---|---|
| Test emails (never used for training or tuning) | 16,498 (7,920 legitimate, 8,578 malicious) | DONE |
| Malicious emails blocked | 98.65% (8,462) | DONE |
| Attacks delivered | 17 (0.20%) | DONE |
| Legitimate emails blocked | 17 (0.21%); block precision 99.80% | DONE |
| Sent to quarantine | 204 emails (1.24%) | DONE |
| Errors at a 0.5 threshold | sender 765 · language 114 · links 8,403 · combined 90 | DONE |
| One 0.5 threshold vs two thresholds | missed 36 → 17 · wrongly rejected 54 → 17 | DONE |
| Ling corpus (no headers), phishing caught | 71.4% → 94.5% → 97.8% | DONE |
| PayPal example | sender 1.000 · language 0.9999 · link 0.0002 → combined 0.9996 → Block | DONE |
| Thresholds | 0.12 / 0.92 | DONE |
| Fusion weights | language +4.76 · sender +2.67 · links +0.13 · has_url −0.18 | DONE |
| Parity test | 40/40 identical decisions, max difference 6.3e-4 | DONE |
| Speed | ≈ 285 ms per email, laptop CPU | DONE |
| Capacity of one process | ≈ 12,600 emails/hour (3,600 ÷ 0.285) | ESTIMATE |
| Language-model training | 2 epochs, 47,016 emails, Tesla T4, 20.6 min | DONE |
| Mail-server integration, feedback loop, containers, recent data | — | PLAN |
