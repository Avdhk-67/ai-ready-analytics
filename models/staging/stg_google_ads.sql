-- Google Ads daily export. Cost is in MICROS (1,000,000 = 1 USD).
select
    cast(date as date)                                   as ad_date,
    'google'                                             as channel,
    lower(replace(trim(campaign_name), ' ', '_'))        as campaign,
    impressions,
    clicks,
    cost_micros / 1000000.0                              as spend_usd,
    conversions                                          as platform_conversions,
    cast(loaded_at as timestamp)                         as loaded_at
from {{ ref('raw_google_ads') }}
