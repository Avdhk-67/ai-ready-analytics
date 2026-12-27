-- Grain: model version. Accuracy is measured ONLY on human-audited tickets; auto-route share is
-- measured on all scored tickets (it needs no label).
select
    model_version,
    count(*)                                                         as tickets_scored,
    count(*) filter (where is_audited)                               as audited_tickets,
    avg(case when is_correct then 1.0 else 0.0 end) filter (where is_audited) as accuracy_audited,
    avg(confidence)                                                  as avg_confidence,
    avg(case when is_auto_routed then 1.0 else 0.0 end)              as auto_route_share,
    avg(case when is_correct then 1.0 else 0.0 end)
        filter (where is_audited and is_auto_routed)                 as auto_route_accuracy_audited
from {{ ref('fct_ticket_predictions') }}
group by 1
