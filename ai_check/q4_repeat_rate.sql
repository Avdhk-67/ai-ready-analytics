-- Question: "What share of customers come back to buy again within 30 days?"
select count(*) filter (where n > 1) * 1.0 / count(*) as answer
from (select customer_id, count(*) as n from raw.raw_orders
      where customer_id is not null group by 1)
