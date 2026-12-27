-- Question: "What was Google's ROAS in Q1?"  (join orders to daily spend)
select sum(o.gross_amount) / sum(g.cost_micros / 1000000.0) as answer
from raw.raw_orders o
join raw.raw_google_ads g
  on cast(o.created_at as date) = g.date
 and o.utm_campaign = lower(replace(g.campaign_name, ' ', '_'))
where o.utm_source = 'google'
