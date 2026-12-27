-- A prediction cannot exist before its ticket was created.
select ticket_id, model_version, created_at, scored_at
from {{ ref('fct_ticket_predictions') }}
where scored_at < created_at
