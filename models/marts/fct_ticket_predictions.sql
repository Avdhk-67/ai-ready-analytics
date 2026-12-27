-- Grain: ticket x model version. Model outputs treated as governed data:
-- every prediction is joined to the intent taxonomy and, where a human audited the ticket,
-- to the correct answer.
select
    p.ticket_id,
    p.model_version,
    t.created_at,
    t.customer_id,
    p.predicted_label,
    i.category                                           as predicted_category,
    p.confidence,
    p.second_label,
    p.scored_at,
    t.is_audited,
    t.audit_label,
    case when t.is_audited then p.predicted_label = t.audit_label end as is_correct,
    p.confidence >= {{ var('routing_confidence_threshold') }}          as is_auto_routed,
    case when p.confidence < 0.5 then '1: below 0.5'
         when p.confidence < 0.7 then '2: 0.5 to 0.7'
         when p.confidence < 0.9 then '3: 0.7 to 0.9'
         else '4: 0.9 and above' end                     as confidence_bucket
from {{ ref('stg_ticket_predictions') }} p
join {{ ref('stg_tickets') }} t using (ticket_id)
left join {{ ref('dim_intents') }} i on p.predicted_label = i.intent
