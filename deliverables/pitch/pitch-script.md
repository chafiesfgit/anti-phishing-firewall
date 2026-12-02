# Pitch script — Multi-Vector Anti-Phishing Firewall

Sales-pitch version of Project 18. The academic deck (`../presentation/Project18_Anti-Phishing_Firewall.pptx`) is unchanged and stays the technical backup.

**14 main slides · planned total 16.75 minutes, including a 4-minute live demo on slide 5.** Appendix slides 15–22 are shown only if someone asks.

| # | Slide | Time | Cumulative |
|---|---|---|---|
| 1 | Title | 0.5 min | 0.5 min |
| 2 | Monday morning: an employee opens this email | 1.25 min | 1.75 min |
| 3 | Why classic filters miss it | 1 min | 2.75 min |
| 4 | Our solution: three detectors, one decision | 1.25 min | 4 min |
| 5 | Live demo | 4 min | 8 min |
| 6 | How it decides: three outcomes | 1 min | 9 min |
| 7 | Results on 16,498 emails it had never seen | 1.5 min | 10.5 min |
| 8 | Why combining detectors wins | 1 min | 11.5 min |
| 9 | Fast enough, and where it would fit | 1.25 min | 12.75 min |
| 10 | Built to be trusted | 0.75 min | 13.5 min |
| 11 | Honest risks, and how we would address them | 1.25 min | 14.75 min |
| 12 | Roadmap | 1 min | 15.75 min |
| 13 | The team | 0.25 min | 16 min |
| 14 | Closing | 0.75 min | 16.75 min |

Rule of thumb: if you are behind at slide 7, shorten slides 9 and 11 (the details are in `professional-qa.md`), never the demo or the closing.

---

## Before the presentation (10 minutes before)

1. Open a terminal in `phishing-firewall` and start the app: `.\.venv\Scripts\python.exe app.py`. Wait for `Firewall ready. Open http://127.0.0.1:5000 in your browser.` (the models take a few seconds to load).
2. In the browser, open two tabs: **http://127.0.0.1:5000/** (Analyze) and **http://127.0.0.1:5000/inbox** (Live inbox). On the Live inbox tab click **Reset**; leave the speed on **1 s / email**.
3. Run one analysis once (any email) so the first real analysis in front of the audience is fast.
4. Open a text file with the PayPal email below, ready to copy (three separate copies: sender, subject, body).
5. Zoom the browser to about 125% so the back of the room can read it. Turn off notifications.
6. In PowerPoint, start the slide show; check that you can jump to a slide by typing its number + Enter.

---

## Slide 1 — Title  (0.5 min)

**Say:**

Good morning. We are Sifi Ahmed Chafie and Badachi Sohaib. Today we present our project as a product: a firewall that stops social-engineering emails before they reach your team. In the next fifteen minutes you will see the problem, the product working live, the results, and the honest limits. Let us start with a story.

**Transition →** Let us start with an email that lands in an employee's inbox.

## Slide 2 — Monday morning: an employee opens this email  (1.25 min)

**Say:**

Imagine it is Monday morning. An employee opens this email. It looks like it comes from PayPal, it says the account will be suspended within 24 hours, and it asks to confirm a password and billing details. There is no virus here: the danger is the message itself. It plays on three levers: urgency, fear, and trust in a well-known brand. One click, and the attacker has what they came for.

**Transition →** So why does a normal filter not catch an email like this?

## Slide 3 — Why classic filters miss it  (1 min)

**Say:**

A filter that relies on one signal, such as the link or a list of bad words, is easy to fool. Social engineering spreads its tricks across three places. The sender address paypa1-login.com looks almost real. The language uses urgency and fear, which no antivirus can see. And the link can look harmless: our own link detector gave this link a score of only 0.02 percent. We make no claim about any specific commercial product; our point is that any single signal can be fooled, so we check all three.

**Transition →** So here is what we built.

## Slide 4 — Our solution: three detectors, one decision  (1.25 min)

**Say:**

Here is the product in one picture. Every incoming email is checked by three independent detectors: one reads the sender and the metadata, one reads the language of the message, and one checks the links. Each detector gives a score, and one decision step combines the three scores. The result is one of three actions: deliver to the inbox, hold in quarantine for a person to review, or block. Green, orange and red: you will see these colours again in the demo.

**Transition →** Rather than talk about it, let us show it working.

## Slide 5 — Live demo  (4 min)

**Say:**

Now the live demo. First, on the Analyze page, we paste the PayPal email you just saw: the firewall blocks it and explains why. Second, the Live inbox: forty emails the system has never seen arrive one by one and are sorted live into Inbox, Quarantine and Blocked. Every score is computed live; nothing is pre-recorded. Watch the three detector bars and the final decision.

**Do:** run the demo script below.

**Transition →** That was the product. Now, how exactly does it decide?

## Slide 6 — How it decides: three outcomes  (1 min)

**Say:**

How does it decide? The combined score is a probability between 0 and 100 percent that the email is malicious. Below 12 percent, the email is safe and goes to the inbox. From 92 percent, it is dangerous and is blocked. In between, the system is unsure, so it holds the email for a person to review instead of guessing. We set these two thresholds on separate data, never on the emails we use to report results.

**Transition →** So how well does this work on emails it has never seen?

## Slide 7 — Results on 16,498 emails it had never seen  (1.5 min)

**Say:**

Here are the results on 16,498 emails the system had never seen. 98.65 percent of malicious emails are blocked automatically. Only 0.21 percent of legitimate emails are blocked by mistake: 17 out of 7,920. And only 1.24 percent of all traffic needs a human look. On the right, the number of errors on the same emails: 765 with the sender detector alone, 114 with the language detector alone, and only 90 when we combine all three. One honest detail: in this dataset, malicious means phishing and spam together.

**Transition →** Why does combining the detectors make such a difference?

## Slide 8 — Why combining detectors wins  (1 min)

**Say:**

Why does combining win? Look again at the PayPal email. The link detector was fooled: it scored the link almost zero. But the sender and language detectors were both near 100 percent, so the combined score is 99.96 percent and the email is blocked. One fooled detector does not let the attack through. We see the same effect on our weakest group of emails, which has no sender information: the sender detector alone caught 71 percent of the phishing, the combined system catches 98 percent.

**Transition →** Good results are one thing; can it run in a real company?

## Slide 9 — Fast enough, and where it would fit  (1.25 min)

**Say:**

Speed: one email takes about 285 milliseconds on a normal laptop CPU, with no graphics card. With simple maths, one process working non-stop could handle about 12,600 emails per hour: 3,600 seconds divided by 0.285. That is an estimate, not a load test. Below is where it would sit in a company: between the internet and the company mail server, with a quarantine queue for the IT team. To be clear, this is the target architecture; today the product runs as a web application with a simulated inbox.

**Transition →** Speed is good, but why should you trust what we built?

## Slide 10 — Built to be trusted  (0.75 min)

**Say:**

Why should you trust these numbers? First, we tested the running product against the training results: forty out of forty identical decisions. Second, every input is validated and email text is escaped, so a malicious email cannot inject code into the interface. Third, the code, the four notebooks and the documentation are all written down. And the full development history is on GitHub.

**Transition →** Now the honest part: the risks.

## Slide 11 — Honest risks, and how we would address them  (1.25 min)

**Say:**

We want to be honest about the risks. The training data is old: public collections from the 2000s; we would retrain on recent emails. The link detector is weak on email links because it learned from web pages; we would train it on real email links. The dataset puts phishing and spam under one label; we would separate them. And today the inbox is simulated; the next step is a pilot on a real mail server.

**Transition →** Which brings us to the roadmap.

## Slide 12 — Roadmap  (1 min)

**Say:**

Here is the roadmap. First, connect the firewall to a real company mail flow. Second, a feedback loop: every quarantine decision made by a person becomes new training data. Third, modern training data. Fourth, package everything in containers so it installs the same way everywhere. Fifth, a link model trained on real email links. All of these are plans; none of them is built yet.

**Transition →** Before we close, the team behind it.

## Slide 13 — The team  (0.25 min)

**Say:**

We are a team of two: Sifi Ahmed Chafie and Badachi Sohaib. We are fourth-year engineering students, and this is Project 18 of our Data Mining module. Together we built the data pipeline, the models, the application and the documentation you saw today. Everything is in one repository, with its full history.

**Transition →** To close.

## Slide 14 — Closing  (0.75 min)

**Say:**

To sum up. Three detectors, one decision. On sixteen thousand emails it had never seen, it blocks 98.65 percent of malicious emails and blocks only 0.21 percent of legitimate ones. And it runs in about a third of a second per email on a laptop. Thank you; we are happy to take your questions.

**Transition →** (Questions. For technical questions, jump to the Technical backup slides.)

---

## Live demo script (slide 5, 3–4 minutes)

| Time | Do | Say / point at |
|---|---|---|
| 0:00–0:15 | Leave the slide show (Alt+Tab) and switch to the **Analyze** tab. | “This is the firewall running on this laptop, no internet needed for the analysis.” |
| 0:15–0:50 | Paste the PayPal **Sender**, **Subject** and **Body** (below) into the three fields. Click **Analyze**. | “This is exactly the email from the story.” |
| 0:50–1:40 | Point at the red **BLOCK** banner, then the three **Detectors** bars, then the black marker on the **Decision policy** scale, then **Why?** | “Blocked, 99.96 percent. Sender: 100 percent. Language: more than 99.9. Links: less than 0.1 — the link detector was fooled, and the email is still blocked. The black marker sits far in the red zone. And here the system explains its decision in plain words.” |
| 1:40–2:00 | *(Optional, only if on time)* Paste the meeting email (below), click **Analyze**. | “A normal email: **Deliver**, combined score about 0.08 percent.” |
| 2:00–2:15 | Click **Live inbox** in the top menu. Speed stays at **1 s / email**. Click **Start simulation**. | “Forty emails it has never seen. Each one is analysed live as it arrives.” |
| 2:15–3:00 | Let it run (about 40 seconds). Point at the three folders filling up. | “Green is the inbox, orange is held for review, red is blocked. The ticks compare each decision with the true label.” |
| 3:00–3:40 | When **Simulation summary** appears, point at the cards: **15 / 18** phishing blocked, **2** attacks delivered, **15 / 22** legitimate delivered, **2** legitimate blocked, **6** quarantined, average time. Click the card **“chicago meeting site”** (red ✗ in the Inbox) to open its details, then close it. | “We chose these forty emails to include two misses and two wrong blocks on purpose, so you see the weaknesses too. This miss is a polite hotel advertisement: no urgency, no threat — spam, not social engineering. On the full test set, misses are 0.20 percent.” |
| 3:40–3:50 | Alt+Tab back to PowerPoint, go to slide 6. | “So how does it decide?” |

Expected values (verified in the report and screenshots): PayPal → **Block**, combined 99.96%, sender 100.0%, language >99.9%, links <0.1%. Meeting → **Deliver**, combined 0.08%. Live inbox → **17 delivered / 6 quarantined / 17 blocked**. The average time shown by the app depends on the laptop (about 300 ms in our screenshot).

### PayPal email (copy-paste)

- **Sender:** `PayPal Security <security@paypa1-login.com>`
- **Subject:** `Urgent: your account will be suspended`
- **Body:**

```text
Dear customer,

We detected unusual activity on your account. Your account will be suspended within 24 hours unless you verify your identity immediately.

Click here to confirm your password and billing information:
http://paypa1-login.com/verify

Failure to verify will result in permanent account closure.

PayPal Security Team
```

### Meeting email (optional, copy-paste)

- **Sender:** `Karim Benali <karim.benali@example.edu>`
- **Subject:** `Meeting moved to Thursday`
- **Body:**

```text
Hi everyone,

The project meeting is moved to Thursday at 10am in room B12, because the lab is booked on Wednesday.

Please bring your progress notes on the data preprocessing part. We will also plan the report structure.

See you Thursday,
Karim
```

---

## Fallback plan if the live demo fails

Do not debug in front of the audience. Say: “The live system is not responding, so here are screenshots of the same run,” and continue.

1. In the slide show, type **21** + Enter: **Demo backup — Analyze page**. Tell the same story as steps 0:50–1:40 above (Block 99.96%, link detector fooled, still blocked).
2. Type **22** + Enter: **Demo backup — Live inbox**. Say: 17 delivered, 6 quarantined, 17 blocked; two misses and two wrong blocks kept on purpose; the detail window shows the three scores and the reasons.
3. Type **6** + Enter to come back to the main story. The fallback takes about 1.5 minutes instead of 4: use the time saved for questions.
4. Second fallback, if PowerPoint itself has a problem: the same screenshots are in `deliverables/pitch/assets/` (`app-analyze.png`, `app-inbox.png`, `app-inbox-modal.png`).

Typical failure causes to check *before* the presentation: the app was not started from the `.venv`; port 5000 is already used by another program; `models/distilbert_body/model.safetensors` is missing.

---

## Appendix slides (only if asked)

| # | Slide | Use it when asked about |
|---|---|---|
| 15 | Technical backup (divider) | (section divider) |
| 16 | Technical backup — architecture detail | model names, how each detector works |
| 17 | Technical backup — the A/B/C split | data leakage, how the test set was protected |
| 18 | Technical backup — what the decision model learned | why Logistic Regression, weights |
| 19 | Technical backup — results table and ROC curves | full metrics (F1, ROC-AUC), per-model comparison |
| 20 | Technical backup — decision policy on split C | how the thresholds were chosen, exact counts |
| 21 | Demo backup — Analyze page (PayPal email) | demo fallback |
| 22 | Demo backup — Live inbox (40 unseen emails) | demo fallback |

Speaker notes for these slides are in the .pptx (Notes pane).
