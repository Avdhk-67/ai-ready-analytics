-- One row per order. The raw feed contains orders loaded twice.
-- Channel is derived from utm_source (aliases such as fb / instagram are Meta).
with deduped as (
    select * from {{ ref('raw_orders') }}
    qualify row_number() over (partition by order_id order by created_at) = 1
)
select
    order_id,
    customer_id,
    customer_id is null                                  as is_guest_order,
    cast(created_at as timestamp)                        as ordered_at,
    cast(created_at as date)                             as order_date,
    case lower(trim(utm_source))
        when 'google'    then 'google'
        when 'facebook'  then 'meta'
        when 'fb'        then 'meta'
        when 'instagram' then 'meta'
        when 'tiktok'    then 'tiktok'
        else null
    end                                                  as channel,
    lower(replace(trim(utm_campaign), ' ', '_'))         as campaign,
    cast(gross_amount as double)                         as gross_amount,
    status,
    case when status = 'completed' then cast(gross_amount as double) else 0.0 end as net_revenue
from deduped
