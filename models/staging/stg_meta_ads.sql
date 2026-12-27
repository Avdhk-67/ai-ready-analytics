-- Meta export. Spend is already USD. The export re-delivers some rows, so we keep
-- one row per (date, campaign): the earliest load wins.
select
    cast(date_start as date)                             as ad_date,
    'meta'                                               as channel,
    lower(replace(trim(campaign), ' ', '_'))             as campaign,
    impressions,
    link_clicks                                          as clicks,
    cast(spend as double)                                as spend_usd,
    purchases                                            as platform_conversions,
    cast(loaded_at as timestamp)                         as loaded_at
from {{ ref('raw_meta_ads') }}
qualify row_number() over (
    partition by cast(date_start as date), lower(replace(trim(campaign), ' ', '_'))
    order by loaded_at
) = 1
