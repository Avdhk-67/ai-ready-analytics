-- One row per ticket and model version. A re-scored ticket appears twice in the raw table;
-- the latest score supersedes the earlier one.
select
    ticket_id,
    model_version,
    predicted_label,
    confidence,
    second_label,
    second_confidence,
    cast(scored_at as timestamp)                         as scored_at
from {{ ref('raw_ticket_predictions') }}
qualify row_number() over (partition by ticket_id, model_version order by scored_at desc) = 1
