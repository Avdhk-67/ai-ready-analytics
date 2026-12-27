-- Question: "What share of tickets can we auto-route at 70% confidence?"
select avg(case when confidence >= 0.7 then 1.0 else 0.0 end) as answer
from raw.raw_ticket_predictions
