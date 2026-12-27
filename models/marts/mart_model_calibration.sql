-- Grain: model version x confidence bucket. A well-calibrated model is right about as often
-- as it says it is; gap = average confidence minus actual accuracy (positive = over-confident).
select
    model_version,
    confidence_bucket,
    count(*) filter (where is_audited)                               as audited_tickets,
    avg(confidence) filter (where is_audited)                        as avg_confidence,
    avg(case when is_correct then 1.0 else 0.0 end) filter (where is_audited) as accuracy_audited,
    avg(confidence) filter (where is_audited)
      - avg(case when is_correct then 1.0 else 0.0 end) filter (where is_audited) as confidence_gap
from {{ ref('fct_ticket_predictions') }}
group by 1, 2
