-- Question: "What was total revenue in Q1 2026?"
select sum(gross_amount) as answer from raw.raw_orders
