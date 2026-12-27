# Metric definitions

Every number the AI tool reports must come from `marts.mart_channel_monthly`,
`marts.fct_ad_performance_daily` or `marts.mart_retention_cohorts`, using these definitions.
All data is **synthetic** (fictional shop "Northwind Outfitters", 1 Jan to 31 Mar 2026).

| Metric | Formula | Source and grain | Watch out for |
|---|---|---|---|
| **Spend (USD)** | sum of platform cost after unit conversion and de-duplication | `int_ad_spend_daily`, date x channel x campaign | Google reports micros (/1,000,000), TikTok reports cents (/100). Meta re-delivers rows. |
| **Impressions, Clicks** | sum as reported | same | Meta calls clicks `link_clicks`. |
| **CTR** | clicks / impressions | `mart_channel_monthly` | Ratio of sums, never an average of daily ratios. |
| **CPC (USD)** | spend / clicks | `mart_channel_monthly` | Same: ratio of sums. |
| **Attributed order** | non-cancelled order whose `utm_source` maps to a paid channel (google, meta, tiktok) | `fct_orders` | Last-click only. `fb`, `facebook` and `instagram` all mean Meta. Organic/email/direct are not attributed. |
| **Net revenue** | order `gross_amount` if status is `completed`, else 0 | `fct_orders` | Refunded and cancelled orders count as 0. Double-loaded orders are removed first. |
| **ROAS** | attributed net revenue / spend, same channel and period | `mart_channel_monthly` | This is OUR ROAS from shop orders. It is not the ROAS inside each ad platform, which over-counts (see `platform_overcount_ratio`). |
| **New customer** | a customer whose first non-cancelled order is attributed to that channel | `fct_ad_performance_daily.new_customers` | Guest orders (no customer id, about 3%) can never be "new", so CAC is slightly overstated. |
| **CAC (USD)** | spend / new customers attributed to that channel | `mart_channel_monthly` | Divide by NEW customers, not all customers. |
| **Platform overcount ratio** | platform-reported conversions / our attributed orders | `mart_channel_monthly` | About 1.3 to 1.5 for Google and Meta. TikTok reports none. |
| **30-day repeat rate** | customers with another non-cancelled order within 30 days of their first / customers in the cohort | `mart_retention_cohorts`, grain first-order month | Shown only for cohorts where every customer has had 30 days to come back. March shows no value on purpose. |

## Rules that apply everywhere
1. Aggregate to a common grain BEFORE joining two fact tables (fan-out otherwise).
2. Ratios are computed as a ratio of sums over the period asked for.
3. Time is UTC calendar day for both ads and orders.
4. Cancelled orders are never revenue, never attributed, never a customer's "first order".
