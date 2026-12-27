{{ config(severity='warn') }}
-- Monthly spend per channel vs the client's own report, tolerance 1%.
-- WARN (not error): a known gap, TikTok has no export for 10-11 Feb. See docs/KNOWN_ISSUES.md.
select m.month, m.channel, round(m.spend_usd, 2) as mart_spend, c.client_reported_spend,
       round(100.0 * (m.spend_usd - c.client_reported_spend) / c.client_reported_spend, 2) as pct_diff
from {{ ref('mart_channel_monthly') }} m
join {{ ref('client_reported_spend') }} c using (month, channel)
where abs(m.spend_usd - c.client_reported_spend) > 0.01 * c.client_reported_spend
