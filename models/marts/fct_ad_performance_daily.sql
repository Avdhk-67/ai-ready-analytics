-- Grain: ad_date x channel x campaign.
-- Orders are aggregated to that SAME grain BEFORE joining to spend. Joining raw orders to
-- daily spend would repeat each day's spend once per order (a fan-out) and inflate it.
with orders_by_day as (
    select
        order_date                                       as ad_date,
        channel,
        campaign,
        count(*) filter (where status <> 'cancelled')    as attributed_orders,
        sum(net_revenue)                                 as attributed_net_revenue,
        count(*) filter (where is_new_customer_order)    as new_customers
    from {{ ref('fct_orders') }}
    where channel is not null
    group by 1, 2, 3
)
select
    coalesce(s.ad_date, o.ad_date)                       as ad_date,
    coalesce(s.channel, o.channel)                       as channel,
    coalesce(s.campaign, o.campaign)                     as campaign,
    coalesce(s.spend_usd, 0)                             as spend_usd,
    coalesce(s.impressions, 0)                           as impressions,
    coalesce(s.clicks, 0)                                as clicks,
    s.platform_conversions,
    coalesce(o.attributed_orders, 0)                     as attributed_orders,
    coalesce(o.attributed_net_revenue, 0)                as attributed_net_revenue,
    coalesce(o.new_customers, 0)                         as new_customers
from {{ ref('int_ad_spend_daily') }} s
full outer join orders_by_day o
    on s.ad_date = o.ad_date and s.channel = o.channel and s.campaign = o.campaign
