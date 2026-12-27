-- Grain: month x channel. This is the table the AI tool should query for channel performance.
select
    strftime(ad_date, '%Y-%m')                                       as month,
    channel,
    sum(spend_usd)                                                   as spend_usd,
    sum(impressions)                                                 as impressions,
    sum(clicks)                                                      as clicks,
    sum(clicks) * 1.0 / nullif(sum(impressions), 0)                  as ctr,
    sum(spend_usd) / nullif(sum(clicks), 0)                          as cpc_usd,
    sum(attributed_orders)                                           as attributed_orders,
    sum(attributed_net_revenue)                                      as attributed_net_revenue,
    sum(attributed_net_revenue) / nullif(sum(spend_usd), 0)          as roas,
    sum(new_customers)                                               as new_customers,
    sum(spend_usd) / nullif(sum(new_customers), 0)                   as cac_usd,
    sum(platform_conversions) / nullif(sum(attributed_orders), 0)    as platform_overcount_ratio
from {{ ref('fct_ad_performance_daily') }}
group by 1, 2
