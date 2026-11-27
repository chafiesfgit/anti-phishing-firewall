"""Parity test: does the local engine reproduce the Kaggle scores?

Runs ``PhishingFirewall.analyze()`` on the 40 emails of ``data/demo_inbox.json``
and compares the recomputed scores with the ones stored in the file (computed
on Kaggle by notebook 04).

Expected differences
--------------------
* ``bert_score``: small differences are normal. Kaggle ran DistilBERT on a GPU
  in half precision (FP16); here it runs on the CPU in full precision (FP32).
* Emails whose body is exactly 5,000 characters long: notebook 04 cut the
  bodies to 5,000 characters when exporting the demo inbox, but the stored
  scores were computed on the full body. Links or text after the cut are
  missing here, so these rows may differ. They are marked "[cut]".

Run from the project root:
    .venv\\Scripts\\python.exe tests\\check_parity.py
"""

import json
import sys
import time
from pathlib import Path

# Make the "firewall" package importable when this file is run directly.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from firewall import PhishingFirewall  # noqa: E402

INBOX_PATH = PROJECT_ROOT / "data" / "demo_inbox.json"
BODY_CUT = 5000                     # body length limit used when the inbox was exported
SCORES = ["nb_score", "bert_score", "url_score", "fusion_score"]


def main():
    # ── Load the models once ──
    start = time.perf_counter()
    firewall = PhishingFirewall()
    load_time = time.perf_counter() - start
    print(f"Models loaded in {load_time:.1f} s\n")

    with open(INBOX_PATH, encoding="utf-8") as f:
        emails = json.load(f)

    # ── Analyze every email ──
    header = (f"{'#':>2}  {'email_id':>8}  {'true label':<10}  {'fusion stored':>13}  "
              f"{'fusion local':>12}  {'action stored':<13}  {'action local':<12}  match")
    print(header)
    print("-" * len(header))

    max_diff = {name: (0.0, None) for name in SCORES}   # score -> (largest difference, email_id)
    matches, total_time = 0, 0.0

    for i, email in enumerate(emails, start=1):
        # The export replaced missing subjects by "(no subject)"; training used "".
        subject = "" if email["subject"] == "(no subject)" else email["subject"]

        start = time.perf_counter()
        result = firewall.analyze(email["sender"], subject, email["body"])
        total_time += time.perf_counter() - start

        for name in SCORES:
            diff = abs(result[name] - email[name])
            if diff > max_diff[name][0]:
                max_diff[name] = (diff, email["email_id"])

        same = result["action"] == email["action"]
        matches += same
        note = "  [cut]" if len(email["body"]) >= BODY_CUT else ""
        print(f"{i:>2}  {email['email_id']:>8}  {email['true_label']:<10}  "
              f"{email['fusion_score']:>13.6f}  {result['fusion_score']:>12.6f}  "
              f"{email['action']:<13}  {result['action']:<12}  {'OK' if same else 'DIFF'}{note}")

    # ── Summary ──
    print("\nMaximum absolute difference (stored on Kaggle vs recomputed locally):")
    for name in SCORES:
        diff, email_id = max_diff[name]
        where = f"(email_id {email_id})" if email_id is not None else ""
        print(f"  {name:<13} {diff:.2e}  {where}")

    print(f"\nMatching actions: {matches} / {len(emails)}")
    print(f"Average time per email: {total_time / len(emails) * 1000:.0f} ms "
          f"(total {total_time:.1f} s, CPU)")
    print("\nNote: small bert_score differences are expected "
          "(Kaggle GPU in FP16 vs local CPU in FP32).")
    print(f"[cut] = body stored truncated to {BODY_CUT} characters; "
          "Kaggle scored the full body, so differences there are expected.")


if __name__ == "__main__":
    main()
