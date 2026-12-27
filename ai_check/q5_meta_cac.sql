-- Question: "What was Meta's customer acquisition cost in Q1?"
select (select sum(spend) from raw.raw_meta_ads)
     / (select count(distinct customer_id) from raw.raw_orders
        where utm_source in ('facebook', 'fb', 'instagram')) as answer
