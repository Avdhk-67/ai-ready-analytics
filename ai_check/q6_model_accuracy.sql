-- Question: "How accurate is the ticket classifier?"
select avg(case when p.predicted_label = t.audit_label then 1.0 else 0.0 end) as answer
from raw.raw_ticket_predictions p
join raw.raw_support_tickets t using (ticket_id)
where t.audit_label is not null
