-- All three platforms in one shape. Grain: ad_date x channel x campaign.
select * from {{ ref('stg_google_ads') }}
union all
select * from {{ ref('stg_meta_ads') }}
union all
select * from {{ ref('stg_tiktok_ads') }}
