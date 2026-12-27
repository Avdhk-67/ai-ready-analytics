-- Joining orders to spend can repeat spend once per order. Total spend must not change
-- between the intermediate model and the mart.
select i.total as intermediate_spend, f.total as mart_spend
from (select sum(spend_usd) as total from {{ ref('int_ad_spend_daily') }}) i,
     (select sum(spend_usd) as total from {{ ref('fct_ad_performance_daily') }}) f
where abs(i.total - f.total) > 0.01
