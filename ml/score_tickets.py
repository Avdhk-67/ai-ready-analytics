"""Score support tickets with BOTH models and write the raw tables the dbt project reads.

Real: BANKING77 test messages (never seen in training) and their human labels.
Synthetic: timestamps, customer links, which tickets were audited, and a few injected
scoring defects (re-scored rows, missing rows) so the dbt tests have something to catch.

Run from the repo root:  python -m ml.score_tickets --model-dir ml/artifacts/distilbert-banking77
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from datasets import load_dataset
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

from ml.predict import IntentClassifier

ROOT = Path(__file__).resolve().parents[1]
THRESHOLD = 0.70


def category(intent: str) -> str:
    """Rule-based grouping of the 77 intents into 7 business categories (demo grouping)."""
    intent = intent.lower()
    rules = [("fx", ["exchange", "currency", "fiat"]),
             ("transfers", ["transfer", "beneficiary", "receiving"]),
             ("top_ups", ["top_up", "topping"]),
             ("cash_atm", ["atm", "cash", "withdrawal"]),
             ("cards", ["card", "pin", "contactless", "apple_pay", "passcode", "swallowed"]),
             ("account_security", ["identity", "verify", "age_limit", "personal_details", "account", "terminate", "source_of_funds", "country", "phone"]),
             ("payments_fees", ["refund", "charge", "fee", "payment", "debit", "pending", "reverted", "balance"])]
    for name, keys in rules:
        if any(k in intent for k in keys):
            return name
    return "other"


def main(model_dir: str):
    rng = np.random.default_rng(11)
    ds = load_dataset("PolyAI/banking77")
    names = ds["train"].features["label"].names
    test_text, test_y = ds["test"]["text"], np.array(ds["test"]["label"])
    n = len(test_text)

    base = make_pipeline(TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True), LogisticRegression(max_iter=1000, C=20))
    base.fit(ds["train"]["text"], ds["train"]["label"])
    bp = base.predict_proba(test_text)
    clf = IntentClassifier(model_dir)

    start = pd.Timestamp("2026-01-01")
    created = start + pd.to_timedelta(rng.integers(0, 90 * 86400, n), unit="s")
    custs = pd.read_csv(ROOT / "seeds/raw_orders.csv").customer_id.dropna().unique()
    cust = np.where(rng.random(n) < 0.85, rng.choice(custs, n), None)
    audited = rng.random(n) < 0.15
    tickets = pd.DataFrame({"ticket_id": [f"T{i:06d}" for i in range(1, n + 1)], "customer_id": cust,
                            "created_at": created, "message": test_text,
                            "audit_label": np.where(audited, [names[y] for y in test_y], None)})
    tickets = tickets.sort_values("created_at").reset_index(drop=True)
    order = {t: i for i, t in enumerate(tickets.ticket_id)}
    idx = sorted(range(n), key=lambda i: order[f"T{i + 1:06d}"])

    rows = []
    for i in idx:
        tid, ts = f"T{i + 1:06d}", tickets.loc[order[f"T{i + 1:06d}"], "created_at"]
        top2 = np.argsort(-bp[i])[:2]
        rows.append(dict(ticket_id=tid, model_version="tfidf_logreg_v1", predicted_label=names[top2[0]],
                         confidence=round(float(bp[i][top2[0]]), 4), second_label=names[top2[1]],
                         second_confidence=round(float(bp[i][top2[1]]), 4),
                         scored_at=ts + pd.Timedelta(days=1)))
        (l1, p1), (l2, p2) = clf.predict(test_text[i], top_k=2)
        rows.append(dict(ticket_id=tid, model_version="distilbert_ft_v1", predicted_label=l1, confidence=p1,
                         second_label=l2, second_confidence=p2,
                         scored_at=ts + pd.Timedelta(minutes=int(rng.integers(1, 30)))))
    preds = pd.DataFrame(rows)

    # ---- ground truth from the CLEAN predictions (before defects are injected) ----
    y_name = {f"T{i + 1:06d}": names[test_y[i]] for i in range(n)}
    aud = set(tickets.loc[audited_mask := tickets.audit_label.notna(), "ticket_id"])
    truth = {"tickets": n, "audited_tickets": len(aud), "threshold": THRESHOLD, "models": {}}
    clean = preds.assign(true=preds.ticket_id.map(y_name))
    for m, g in clean.groupby("model_version"):
        a = g[g.ticket_id.isin(aud)]
        routed = a[a.confidence >= THRESHOLD]
        truth["models"][m] = {"audit_accuracy": round(float((a.predicted_label == a.true).mean()), 4),
                              "auto_route_share_all": round(float((g.confidence >= THRESHOLD).mean()), 4),
                              "audit_auto_route_share": round(float(len(routed) / len(a)), 4),
                              "audit_auto_route_accuracy": round(float((routed.predicted_label == routed.true).mean()), 4)}
    json.dump(truth, open(ROOT / "reference/truth_tickets.json", "w"), indent=2)

    # ---- inject scoring defects: re-scored rows and unscored tickets (distilbert only) ----
    d = preds[preds.model_version == "distilbert_ft_v1"]
    dup = d.sample(9, random_state=3).assign(scored_at=lambda x: x.scored_at + pd.Timedelta(days=1))
    drop_ids = d.sample(6, random_state=4).ticket_id
    preds = pd.concat([preds[~((preds.model_version == "distilbert_ft_v1") & preds.ticket_id.isin(drop_ids))], dup])
    preds = preds.sort_values(["scored_at", "ticket_id"]).reset_index(drop=True)

    tickets.to_csv(ROOT / "seeds/raw_support_tickets.csv", index=False)
    preds.to_csv(ROOT / "seeds/raw_ticket_predictions.csv", index=False)
    pd.DataFrame({"intent": names, "category": [category(x) for x in names]}).to_csv(ROOT / "seeds/dim_intents.csv", index=False)
    print(json.dumps(truth, indent=1))
    print(len(tickets), "tickets;", len(preds), "prediction rows; categories:",
          pd.Series([category(x) for x in names]).value_counts().to_dict())


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-dir", default="ml/artifacts/distilbert-banking77")
    main(ap.parse_args().model_dir)
