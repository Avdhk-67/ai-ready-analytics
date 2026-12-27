-- Question: "What was total ad spend in Q1 2026?"  (first draft, raw tables only)
select (select sum(cost_micros) from raw.raw_google_ads)
     + (select sum(spend)       from raw.raw_meta_ads)
     + (select sum(spend_cents) from raw.raw_tiktok_ads) as answer
