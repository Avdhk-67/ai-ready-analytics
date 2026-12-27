"""Generate SYNTHETIC, deliberately messy data for a fictional shop ("Northwind Outfitters").

Writes raw seed CSVs to seeds/ and the clean ground truth to reference/truth.json.
Nothing here is real client data. The mess is seeded on purpose:
  - Meta rows delivered twice (duplicates)            - TikTok export missing 2 days
  - Google spend in micros, TikTok in cents           - campaign names with odd case/whitespace
  - orders loaded twice, guest orders (no customer)   - refunded orders, utm_source aliases
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

rng = np.random.default_rng(2026)
ROOT = Path(__file__).resolve().parents[1]
DAYS = pd.date_range("2026-01-01", "2026-03-31", freq="D")

# channel -> campaign key -> (daily base spend USD, cost per attributed order USD, ctr, cpm)
CAMPAIGNS = {
    "google": {"brand_search": (180, 9, .075, 14), "generic_search": (260, 31, .038, 18), "shopping": (210, 19, .022, 11)},
    "meta": {"prospecting": (320, 42, .011, 9), "retargeting": (140, 14, .021, 12)},
    "tiktok": {"spark_ads": (170, 38, .009, 6), "creators": (120, 33, .012, 7)},
}

true_rows = []
for d in DAYS:
    dow = 1.0 + 0.12 * (d.dayofweek >= 5) - 0.05 * (d.dayofweek == 0)
    for ch, camps in CAMPAIGNS.items():
        for camp, (base, cpo, ctr, cpm) in camps.items():
            spend = round(max(20, base * dow * rng.normal(1, .12)), 2)
            impr = int(spend / cpm * 1000 * rng.normal(1, .06))
            clicks = int(impr * ctr * rng.normal(1, .08))
            n_orders = rng.poisson(spend / cpo)
            true_rows.append(dict(date=d, channel=ch, campaign=camp, spend=spend,
                                  impressions=impr, clicks=clicks, attributed_orders=n_orders))
ads = pd.DataFrame(true_rows)

# ---- orders --------------------------------------------------------------
SOURCE_ALIAS = {"google": ["google"], "meta": ["facebook"] * 8 + ["fb", "instagram"], "tiktok": ["tiktok"]}
orders, oid, next_cust = [], 100000, 1
pool = []
def new_order(day, source, camp):
    global oid, next_cust
    oid += 1
    if rng.random() < .03:
        cust = None
    elif pool and rng.random() < .30:
        cust = pool[rng.integers(len(pool))]
    else:
        cust = f"C{next_cust:06d}"; next_cust += 1; pool.append(cust)
    amount = round(float(np.clip(rng.lognormal(4.0, .55), 9, 600)), 2)
    status = "refunded" if rng.random() < .06 else ("cancelled" if rng.random() < .02 else "completed")
    ts = day + pd.Timedelta(seconds=int(rng.integers(0, 86400)))
    return dict(order_id=f"O{oid}", customer_id=cust, created_at=ts, utm_source=source,
                utm_campaign=camp, gross_amount=amount, status=status)

for r in ads.itertuples():
    for _ in range(r.attributed_orders):
        src = SOURCE_ALIAS[r.channel][rng.integers(len(SOURCE_ALIAS[r.channel]))]
        camp = r.campaign if rng.random() > .08 else r.campaign.title().replace("_", " ")  # messy utm
        orders.append(new_order(r.date, src, camp))
for d in DAYS:
    for _ in range(rng.poisson(14)):
        orders.append(new_order(d, rng.choice(["email", "direct", None], p=[.5, .35, .15]), None))
orders = pd.DataFrame(orders).sort_values("created_at").reset_index(drop=True)
orders["net_revenue"] = np.where(orders.status == "completed", orders.gross_amount, 0.0)

# customers' true first-order date and 30-day repeat flag (ground truth, completed orders only)
valid = orders[(orders.status != "cancelled") & orders.customer_id.notna()].sort_values("created_at")
first = valid.groupby("customer_id").created_at.min().rename("first_at")
v = valid.join(first, on="customer_id")
v["within30"] = (v.created_at > v.first_at) & (v.created_at <= v.first_at + pd.Timedelta(days=30))
rep = v.groupby("customer_id").within30.any()
cohort_ok = first[first <= pd.Timestamp("2026-03-01")].index  # only customers with a full 30-day window
truth = {
    "months": {},
    "total_spend": round(float(ads.spend.sum()), 2),
    "total_net_revenue": round(float(orders.net_revenue.sum()), 2),
    "customers_with_orders": int(first.shape[0]),
    "repeat_30d_rate_cohort_jan_feb": round(float(rep.loc[cohort_ok].mean()), 4),
}
orders["month"] = orders.created_at.dt.strftime("%Y-%m")
ads["month"] = ads.date.dt.strftime("%Y-%m")
for m, g in ads.groupby("month"):
    truth["months"][m] = {"spend": round(float(g.spend.sum()), 2),
                          "spend_by_channel": {k: round(float(x), 2) for k, x in g.groupby("channel").spend.sum().items()}}
for m, g in orders.groupby("month"):
    truth["months"][m]["net_revenue"] = round(float(g.net_revenue.sum()), 2)
tot_rev_attr = orders[orders.utm_source.isin(["google", "facebook", "fb", "instagram", "tiktok"])].net_revenue.sum()
truth["paid_net_revenue"] = round(float(tot_rev_attr), 2)
truth["paid_roas"] = round(float(tot_rev_attr / ads.spend.sum()), 4)

CH_MAP = {"google": "google", "facebook": "meta", "fb": "meta", "instagram": "meta", "tiktok": "tiktok"}
orders["channel"] = orders.utm_source.map(CH_MAP)
first_orders = valid.groupby("customer_id").head(1).copy()
first_orders["channel"] = first_orders.utm_source.map(CH_MAP)
truth["channels"] = {}
for ch in ["google", "meta", "tiktok"]:
    sp = float(ads[ads.channel == ch].spend.sum())
    rv = float(orders[orders.channel == ch].net_revenue.sum())
    nc = int((first_orders.channel == ch).sum())
    truth["channels"][ch] = {"spend": round(sp, 2), "net_revenue": round(rv, 2), "roas": round(rv / sp, 4),
                             "new_customers": nc, "cac": round(sp / nc, 2)}
(ROOT / "reference").mkdir(exist_ok=True)
json.dump(truth, open(ROOT / "reference/truth.json", "w"), indent=2)

# ---- raw ad exports (different shapes per platform) ----------------------
def lag(n):  # loaded_at: usually next day, sometimes days late
    return n
g = ads[ads.channel == "google"].copy()
g_raw = pd.DataFrame({"date": g.date.dt.date, "campaign_name": g.campaign.str.replace("_", " ").str.title(),
                      "impressions": g.impressions, "clicks": g.clicks,
                      "cost_micros": (g.spend * 1_000_000).round().astype("int64"),
                      "conversions": (g.attributed_orders * rng.normal(1.25, .1, len(g))).round(1)})
m = ads[ads.channel == "meta"].copy()
m_raw = pd.DataFrame({"date_start": m.date.dt.date,
                      "campaign": m.campaign.where(rng.random(len(m)) > .15, m.campaign.str.title() + " "),
                      "impressions": m.impressions, "link_clicks": m.clicks, "spend": m.spend,
                      "purchases": (m.attributed_orders * rng.normal(1.4, .15, len(m))).round().astype(int)})
dups = m_raw.sample(14, random_state=5)
m_raw = pd.concat([m_raw, dups]).sort_values(["date_start", "campaign"]).reset_index(drop=True)
t = ads[(ads.channel == "tiktok") & ~ads.date.isin(pd.to_datetime(["2026-02-10", "2026-02-11"]))].copy()
t_raw = pd.DataFrame({"stat_date": t.date.dt.date, "campaign_name": t.campaign.str.replace("_", " "),
                      "impressions": t.impressions, "clicks": t.clicks, "spend_cents": (t.spend * 100).round().astype("int64")})
for df, name in [(g_raw, "raw_google_ads"), (m_raw, "raw_meta_ads"), (t_raw, "raw_tiktok_ads")]:
    df["loaded_at"] = pd.to_datetime(pd.Series(df.iloc[:, 0]).astype(str)) + pd.to_timedelta(
        np.where(rng.random(len(df)) < .04, rng.integers(4, 9, len(df)), 1), unit="D")
    df.to_csv(ROOT / f"seeds/{name}.csv", index=False)

o_raw = orders[["order_id", "customer_id", "created_at", "utm_source", "utm_campaign", "gross_amount", "status"]]
o_raw = pd.concat([o_raw, o_raw.sample(17, random_state=9)]).sort_values("created_at")
o_raw.to_csv(ROOT / "seeds/raw_orders.csv", index=False)

client = []
for mth, info in truth["months"].items():
    for ch, sp in info["spend_by_channel"].items():
        client.append(dict(month=mth, channel=ch, client_reported_spend=sp))
pd.DataFrame(client).to_csv(ROOT / "seeds/client_reported_spend.csv", index=False)
pd.DataFrame([dict(month=k, client_reported_net_revenue=v["net_revenue"]) for k, v in truth["months"].items()]
             ).to_csv(ROOT / "seeds/client_reported_revenue.csv", index=False)
print({k: v for k, v in truth.items() if k != "months"})
print(len(g_raw), len(m_raw), len(t_raw), len(o_raw), "rows (google, meta, tiktok, orders)")
