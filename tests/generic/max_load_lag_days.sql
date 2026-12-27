{# Flags rows that arrived more than max_days after the day they describe (late data). #}
{% test max_load_lag_days(model, event_date, loaded_at, max_days) %}
select {{ event_date }} as event_date, {{ loaded_at }} as loaded_at,
       date_diff('day', cast({{ event_date }} as date), cast({{ loaded_at }} as date)) as lag_days
from {{ model }}
where date_diff('day', cast({{ event_date }} as date), cast({{ loaded_at }} as date)) > {{ max_days }}
{% endtest %}
