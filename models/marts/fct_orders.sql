-- Grain: one row per order (cancelled orders kept, flagged by status).
-- A customer's first order is their first NON-cancelled order.
with ranked as (
    select
        *,
        case when status <> 'cancelled' and customer_id is not null
             then row_number() over (
                 partition by customer_id, (status <> 'cancelled')
                 order by ordered_at, order_id)
        end                                              as customer_order_number
    from {{ ref('stg_orders') }}
)
select
    order_id, customer_id, is_guest_order, ordered_at, order_date,
    channel, campaign, gross_amount, net_revenue, status,
    coalesce(customer_order_number = 1, false)           as is_new_customer_order
from ranked
