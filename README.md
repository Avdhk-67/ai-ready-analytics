# AI-ready analytics: a fine-tuned model and a tested dbt layer

An AI tool is only as good as the data and definitions underneath it. This project builds both halves
and joins them:

1. **A fine-tuned Hugging Face model** (DistilBERT) that classifies customer-support messages into 77 intents.
2. **A tested dbt data layer** that turns messy ad-platform exports, orders, and **the model's own predictions**
   into documented metrics (ROAS, CAC, retention, model accuracy, auto-routing share).
3. **A check of an AI assistant's SQL** against known numbers, to find out *why* it was wrong and fix the model or the definition.

> Data: ad platforms, orders and customers are **synthetic** (fictional shop, Jan to Mar 2026) with deliberate defects.
> Support messages and their labels are **real** (public BANKING77 dataset, test split, never seen in training);
> their timestamps, customer links and audit sample are synthetic.

```
 BANKING77 ──► fine-tune DistilBERT ──► score support tickets ─┐
 (Hugging Face)   + TF-IDF baseline      (ml/)                  ├─► raw tables ──► dbt staging ──► marts ──► metrics + tests
 ad platforms (Google, Meta, TikTok) + orders ─────────────────┘                                   ▲
                                                                          AI-written SQL checked against known numbers
```

## 1. Fine-tuning (folder `ml/`)

| Model | Test accuracy (3,080 messages) | Macro F1 | Training time |
|---|---|---|---|
| Before tuning: DistilBERT with a random 77-way head | 0.8% (chance is 1.3%) | n/a | n/a |
| TF-IDF + logistic regression baseline | 89.4% | 89.4% | 8 s (CPU) |
| **DistilBERT, fully fine-tuned** | **91.8%** | **91.8%** | 8.4 min (Apple M-series, MPS) |

Method: all weights trained with AdamW (lr 5e-5), warm-up then linear decay, gradient clipping 1.0, batch 32,
4 epochs, seed 42, plain PyTorch loop. Model choice used a 10% validation split; the test set was used once.
The gain over the baseline is +2.3 points: real but modest, and from one seed. Most errors are between
near-duplicate intents (`card_arrival` vs `card_delivery_estimate`); see `ml/results/top_confusions.md`.

## 2. Model outputs as governed data

The tickets are scored by both models and loaded as raw tables. dbt then treats the predictions like any other source:
de-duplicated, joined to an intent taxonomy, tested, and summarised.

On the ~500 human-audited tickets, at a 0.70 confidence threshold:

| Model | Accuracy | Auto-routed share | Accuracy of auto-routed |
|---|---|---|---|
| TF-IDF baseline | 87.3% | 71.1% | 98.6% |
| **Fine-tuned DistilBERT** | **90.3%** | **87.4%** | **96.1%** |

The fine-tuned model automates about 16 points more tickets at a small cost in accuracy on the tickets it routes.
Both models are under-confident (right more often than they claim; see `mart_model_calibration`), the baseline far more so,
which is why it clears the threshold less often. With about 500 audited tickets the margin of error is roughly 2.6 points,
so the 3-point lead on that sample is within noise; the full test set is the more reliable comparison.

## 3. The dbt layer (DuckDB)

- **Staging** fixes each source: Google cost in micros and TikTok in cents to dollars, Meta re-delivered rows, double-loaded orders, messy campaign names.
- **Marts** hold metrics at a stated grain: orders, customers, daily ad performance, monthly channel results (ROAS, CAC, CTR, CPC), retention cohorts, model performance, calibration and ticket volume.
- **Definitions** for every metric (formula, source, grain, pitfalls) are in [docs/METRICS.md](docs/METRICS.md).
- **38 tests: 30 pass, 8 warn, 0 error** (`dbt build` runs 63 nodes: 9 seeds, 16 models, 38 tests). The warnings are the planted defects being caught, each with its own count:
  14 re-delivered Meta rows, 17 double-loaded orders, 2 missing TikTok days, 23 late-loaded ad rows,
  9 re-scored tickets, 6 unscored tickets, and 1 client-reconciliation miss (TikTok, February).
  Errors are reserved for things that must never happen (revenue not matching the client to the cent,
  spend changing in a join, predictions outside 0 to 1, a prediction scored before its ticket existed, champion accuracy under 85%).

## 4. Checking an AI assistant's answers

Seven business questions, first-draft SQL from raw tables versus these marts versus the ground truth
([details and root causes](docs/AI_CHECK.md)):

| Question | AI first draft | Our marts | Truth |
|---|---|---|---|
| Total ad spend | 131,500 (after fixing units) | 128,482 | 129,018 |
| Total revenue | 466,062 | 425,701 | 425,701 |
| Google ROAS | 0.29 | 3.52 | 3.52 |
| 30-day repeat rate | 30.6% | 28.1% | 28.1% |
| Meta CAC | $31.45 | $39.39 | $39.39 |
| Classifier accuracy | 88.8% | 90.3% | 90.3% |
| Auto-route share at 70% | 79.3% | 87.4% | 87.4% |

The most instructive miss is Google ROAS: joining orders to daily spend repeated each day's spend once per order,
counting $731,933 of spend against a real $59,884 (12.2x). The remaining -0.42% on spend is a real hole in the source
(TikTok has no export for 10 and 11 Feb). It is flagged by tests and written up in
[docs/KNOWN_ISSUES.md](docs/KNOWN_ISSUES.md), not patched over.

## Run it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
dbt build --profiles-dir .                  # seeds, models and tests, about 3 seconds
python scripts/ai_answer_check.py           # AI drafts vs marts vs truth
dbt docs generate --profiles-dir . && dbt docs serve --profiles-dir .
```

Optional, to retrain and re-score (needs PyTorch, about 10 minutes on a laptop):

```bash
pip install -r ml/requirements-ml.txt
python -m ml.baseline && python -m ml.train        # baseline and fine-tuning, saves to ml/artifacts/
python -m ml.score_tickets                         # rewrites the ticket and prediction seeds
```

## Layout

```
ml/        baseline, fine-tuning, inference, error analysis, ticket scoring, saved results
seeds/     raw exports as CSV (ad platforms, orders, client reports, tickets, predictions, intent taxonomy)
models/    dbt: staging, intermediate, marts
tests/     reusable generic tests and singular tests (fan-out, client reconciliation, model quality gate)
docs/      METRICS.md, KNOWN_ISSUES.md, AI_CHECK.md
ai_check/  the AI's first-draft SQL for each question
scripts/   synthetic data generator and the answer-check runner
reference/ ground truth computed before the defects were added
```

## Limitations

- Runs on DuckDB so anyone can reproduce it. It was **not** run on Snowflake or BigQuery; porting needs a new profile and a few function changes.
- One training run with one seed; the +2.3 point gain has no confidence interval.
- Attribution is last-click from UTM tags only. Ticket volumes and retention differences between months come from the synthetic generator and mean nothing.
- The AI check is seven questions, not a benchmark. The traps were seeded on purpose and the drafts were written by Claude knowing the data was messy.
- Built with an AI assistant (Claude). Every number above comes from a run in this repo.
