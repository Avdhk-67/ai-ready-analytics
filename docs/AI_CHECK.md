# Checking an AI tool's answers

Seven business questions were put to an AI assistant (Claude) with only the RAW table schemas.
Its first-draft SQL is in `ai_check/`. `scripts/ai_answer_check.py` runs each draft next to the
answer from our marts and the ground truth (`reference/truth.json`, computed from the clean data
before the mess was added).

**Fairness note, please read:** the first-draft SQL was written by Claude, the same assistant that helped build this project, from the raw table schemas only. Because it knew the data was messy, treat the drafts as illustrative first attempts, not as a measured failure rate of any AI tool. The traps were seeded on purpose. The point is the method: ask, compare with a known number, find the cause, fix the model or the definition. Rerun it with your own assistant and your own questions.

| Question | AI first draft | Our marts | Truth | AI error | Our error |
|---|---|---|---|---|---|
| Q1 total ad spend (draft 1) | 59,886,403,206 | 128,482 | 129,018 | +46 million % | -0.42% |
| Q1 total ad spend (draft 2) | 131,500 | 128,482 | 129,018 | +1.9% | -0.42% |
| Q2 total revenue | 466,062 | 425,701 | 425,701 | +9.5% | 0.00% |
| Q3 Google ROAS | 0.29 | 3.52 | 3.52 | -91.7% | 0.00% |
| Q4 30-day repeat rate | 30.6% | 28.1% | 28.1% | +8.9% | +0.01% |
| Q5 Meta CAC | 31.45 | 39.39 | 39.39 | -20.2% | -0.01% |
| Q6 classifier accuracy | 88.8% | 90.3% | 90.3% | -1.7% | -0.02% |
| Q7 auto-route share (70%) | 79.3% | 87.4% | 87.4% | -9.3% | -0.03% |

## Why each one was wrong

1. **Spend, draft 1:** Google reports cost in micros and TikTok in cents. Summing them as if they were dollars is off by about a million times.
2. **Spend, draft 2:** units fixed, but Meta delivered 14 rows twice (+$3,018.19) and TikTok is missing two days (-$536.23). Net +$2,481.96, which is exactly the gap. Our -0.42% is the TikTok gap, which is a real hole in the source data (see KNOWN_ISSUES.md).
3. **Revenue:** the draft sums gross amounts, so refunded ($29,243) and cancelled ($9,930) orders count as money, and 17 double-loaded orders ($1,286) count twice. The parts overlap slightly, so they sum to a little more than the total gap of $40,361.
4. **Google ROAS (-92%):** the draft joins orders to daily spend. Each day's spend row matched many orders, so spend was repeated once per order: **$731,933 of spend counted, against $59,884 real (12.2x)**. Messy campaign names also dropped 300 of 3,695 Google orders. This is the join fan-out: the row count of the join (3,395) is not the row count of either input.
5. **Repeat rate:** "more than one order, ever" is not "within 30 days". It also counts cancelled and double-loaded orders. The metric was never defined, so the AI guessed.
6. **Meta CAC:** divided by 1,445 customers (everyone who bought through Meta, including repeat buyers) instead of 1,077 NEW customers, and used spend that still contained the duplicate Meta rows ($45,439 against $42,421).

7. **Classifier accuracy (88.8% vs 90.3%):** two models are scored, and nothing said which one "the classifier" is. The draft averaged both (1,007 rows for about 500 audited tickets) and counted the 9 re-scored duplicates twice.
8. **Auto-route share (79.3% vs 87.4%):** same cause. It blended the fine-tuned model (87.4%) with the baseline (71.1%), because the TF-IDF model is under-confident and clears the 0.70 threshold less often.

## What fixed each one
Each fix is a model or a definition, not a patch on the query: unit conversion and de-duplication in staging, aggregating orders to the ad grain before joining, `net_revenue` defined once, `new_customers` defined once, and the 30-day window written down in `METRICS.md`.
