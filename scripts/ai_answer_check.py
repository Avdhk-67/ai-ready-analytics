"""Run the AI first-draft SQL, the correct mart query and the ground truth side by side."""
import json
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
con = duckdb.connect(str(ROOT / "dev.duckdb"), read_only=True)
truth = json.load(open(ROOT / "reference/truth.json"))
tt = json.load(open(ROOT / "reference/truth_tickets.json"))["models"]["distilbert_ft_v1"]
one = lambda sql: con.execute(sql).fetchone()[0]
draft = lambda f: one((ROOT / "ai_check" / f).read_text())

rows = [
    ("Q1 total ad spend (draft 1)", draft("q1_total_spend_draft1.sql"),
     one("select sum(spend_usd) from marts.mart_channel_monthly"), truth["total_spend"]),
    ("Q1 total ad spend (draft 2)", draft("q1_total_spend_draft2.sql"),
     one("select sum(spend_usd) from marts.mart_channel_monthly"), truth["total_spend"]),
    ("Q2 total revenue", draft("q2_revenue.sql"),
     one("select sum(net_revenue) from marts.fct_orders"), truth["total_net_revenue"]),
    ("Q3 Google ROAS", draft("q3_google_roas.sql"),
     one("select sum(attributed_net_revenue)/sum(spend_usd) from marts.mart_channel_monthly where channel='google'"),
     truth["channels"]["google"]["roas"]),
    ("Q4 30-day repeat rate", draft("q4_repeat_rate.sql"),
     one("select sum(repeat_30d_customers)*1.0/sum(customers) from marts.mart_retention_cohorts where repeat_30d_rate is not null"),
     truth["repeat_30d_rate_cohort_jan_feb"]),
    ("Q5 Meta CAC", draft("q5_meta_cac.sql"),
     one("select sum(spend_usd)/sum(new_customers) from marts.mart_channel_monthly where channel='meta'"),
     truth["channels"]["meta"]["cac"]),
    ("Q6 classifier accuracy", draft("q6_model_accuracy.sql"),
     one("select accuracy_audited from marts.mart_model_performance where model_version='distilbert_ft_v1'"),
     tt["audit_accuracy"]),
    ("Q7 auto-route share (70%)", draft("q7_auto_route_share.sql"),
     one("select auto_route_share from marts.mart_model_performance where model_version='distilbert_ft_v1'"),
     tt["auto_route_share_all"]),
]
out = []
for name, ai, mart, tr in rows:
    out.append({"question": name, "ai_first_draft": ai, "our_mart": mart, "truth": tr,
                "ai_error_pct": round(100 * (ai - tr) / tr, 2), "mart_error_pct": round(100 * (mart - tr) / tr, 2)})
json.dump(out, open(ROOT / "reference/ai_check_results.json", "w"), indent=2)
print(f"{'question':30} {'AI draft':>18} {'our mart':>12} {'truth':>12} {'AI err%':>12} {'mart err%':>10}")
for r in out:
    print(f"{r['question']:30} {r['ai_first_draft']:>18,.4f} {r['our_mart']:>12,.4f} {r['truth']:>12,.4f} {r['ai_error_pct']:>12,.2f} {r['mart_error_pct']:>10,.2f}")
