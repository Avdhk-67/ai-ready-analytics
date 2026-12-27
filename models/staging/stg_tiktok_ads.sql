-- TikTok export. Spend is in CENTS.
select
    cast(stat_date as date)                              as ad_date,
    'tiktok'                                             as channel,
    lower(replace(trim(campaign_name), ' ', '_'))        as campaign,
    impressions,
    clicks,
    spend_cents / 100.0                                  as spend_usd,
    cast(null as double)                                 as platform_conversions,
    cast(loaded_at as timestamp)                         as loaded_at
from {{ ref('raw_tiktok_ads') }}
