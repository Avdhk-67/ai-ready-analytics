-- Net revenue per month must equal what the client reports (to the cent).
select o.month, o.mart_revenue, c.client_reported_net_revenue
from (select strftime(order_date, '%Y-%m') as month, sum(net_revenue) as mart_revenue
      from {{ ref('fct_orders') }} group by 1) o
join {{ ref('client_reported_revenue') }} c on c.month = o.month
where abs(o.mart_revenue - c.client_reported_net_revenue) > 0.01
