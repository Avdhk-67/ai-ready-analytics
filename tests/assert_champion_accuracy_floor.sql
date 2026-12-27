-- Model quality gate: the champion model must stay at or above 85% accuracy on audited tickets.
select model_version, accuracy_audited
from {{ ref('mart_model_performance') }}
where model_version = '{{ var("champion_model") }}' and accuracy_audited < 0.85
