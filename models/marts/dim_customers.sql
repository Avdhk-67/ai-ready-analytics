-- Grain: one row per known customer (guest orders have no customer_id and are excluded).
with o as (
    select * from {{ ref('fct_orders') }}
    where customer_id is not null and status <> 'cancelled'
),
firsts as (
    select customer_id, min(ordered_at) as first_order_at from o group by 1
)
select
    f.customer_id,
    f.first_order_at,
    strftime(f.first_order_at, '%Y-%m')                  as cohort_month,
    count(*)                                             as orders_count,
    sum(o.net_revenue)                                   as lifetime_net_revenue,
    bool_or(o.ordered_at > f.first_order_at
            and o.ordered_at <= f.first_order_at + interval 30 day) as repeated_within_30d,
    f.first_order_at <= (select max(ordered_at) from o) - interval 30 day as has_full_30d_window
from firsts f
join o using (customer_id)
group by f.customer_id, f.first_order_at
