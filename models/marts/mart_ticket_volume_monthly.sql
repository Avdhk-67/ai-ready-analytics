-- Grain: month x predicted category, for the champion model only.
select
    strftime(created_at, '%Y-%m')                                    as month,
    predicted_category,
    count(*)                                                         as tickets,
    count(*) * 1.0 / sum(count(*)) over (partition by strftime(created_at, '%Y-%m')) as share_of_month,
    count(*) filter (where not is_auto_routed)                       as needs_human_tickets,
    count(*) filter (where not is_auto_routed) * 1.0 / count(*)      as needs_human_share
from {{ ref('fct_ticket_predictions') }}
where model_version = '{{ var("champion_model") }}'
group by 1, 2
