{{ config(severity='warn') }}
-- Every ticket must have a prediction from every model version. A gap means the scoring job
-- skipped it, and accuracy / routing numbers are then computed on different tickets per model.
select t.ticket_id, m.model_version
from {{ ref('stg_tickets') }} t
cross join (select distinct model_version from {{ ref('stg_ticket_predictions') }}) m
left join {{ ref('stg_ticket_predictions') }} p
       on p.ticket_id = t.ticket_id and p.model_version = m.model_version
where p.ticket_id is null
