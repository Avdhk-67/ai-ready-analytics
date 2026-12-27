-- Same question, second draft after "fixing the units".
select (select sum(cost_micros) / 1000000.0 from raw.raw_google_ads)
     + (select sum(spend)                   from raw.raw_meta_ads)
     + (select sum(spend_cents) / 100.0     from raw.raw_tiktok_ads) as answer
