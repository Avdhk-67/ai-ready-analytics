# Known data issues (and what we do about them)

All of these are deliberate defects in the SYNTHETIC data, found by tests, not by eye.

| Issue | How it was found | Effect | Handling | Status |
|---|---|---|---|---|
| Meta re-delivers 14 rows | `unique_combination` on raw_meta_ads (warn: 14) | +$3,018.19 spend if not removed | Keep earliest load per date and campaign (`stg_meta_ads`) | Fixed in model |
| 17 orders loaded twice | `unique` on raw_orders.order_id (warn: 17) | +$1,285.65 revenue, inflated order counts | Keep one row per order_id (`stg_orders`) | Fixed in model |
| Google in micros, TikTok in cents | Spotted by comparing to the client report; AI first draft got it wrong | Spend off by 1,000,000x / 100x | Convert in staging | Fixed in model |
| Messy campaign names and utm values | AI-draft join silently dropped 300 of 3,695 Google orders | Lost revenue in joins | Normalise: lower, trim, spaces to underscores | Fixed in model |
| TikTok has no data for 10 and 11 Feb | `no_date_gaps` (warn: 2) and client reconciliation (warn: 1 row, Feb TikTok -6.4%) | Spend short by $536.23 (0.42% of total spend). TikTok Feb ROAS is overstated. | Cannot be fixed in SQL. Ask the client for a backfill. Tests stay at WARN so the build is visible, not hidden. | **Open** |
| 23 ad rows loaded 4 to 8 days late | `max_load_lag_days` (warn: 11 Google, 12 TikTok) | Daily numbers for those days change after first being reported | Report with a 7-day lag, or restate | Open (process) |
| About 3% of orders have no customer id | `is_guest_order` flag | Counted in revenue, never a "new customer" | Documented in METRICS.md | Accepted |
| 9 tickets scored twice by the champion model | `unique_combination` on raw_ticket_predictions (warn: 9) | Double counted in accuracy and routing | Latest score wins (`stg_ticket_predictions`) | Fixed in model |
| 6 tickets never scored by the champion model | `assert_every_ticket_scored_by_every_model` (warn: 6) | Models are compared on different ticket sets. One audited ticket is missing: accuracy 90.26% instead of the clean 90.28%. | Fix the scoring job. Visible as a WARN until then. | **Open** |
| Only about 500 audited tickets | sample size | Accuracy margin of error is about 2.6 points. The champion's lead over the baseline on this sample (90.3 vs 87.3) is within that. The full 3,080-message test set (91.8 vs 89.4) is the more reliable comparison. | Say so wherever the gap is quoted | Accepted |
| Ticket timestamps, customer links and the audit sample are synthetic | by design | The messages and their labels are real (BANKING77). Nothing about when or from whom tickets came is. | Do not read business meaning into ticket volumes | Accepted |
