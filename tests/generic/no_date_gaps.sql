{# Fails for every (partition, date) between the first and last date that has no rows.
   This is how a silently missing export day shows up. #}
{% test no_date_gaps(model, date_column, partition_by) %}
with present as (
    select distinct {{ partition_by }} as p, cast({{ date_column }} as date) as d from {{ model }}
),
bounds as (select p, min(d) as lo, max(d) as hi from present group by p),
calendar as (
    select p, cast(unnest(generate_series(lo, hi, interval 1 day)) as date) as d from bounds
)
select calendar.p as {{ partition_by }}, calendar.d as missing_date
from calendar
left join present on calendar.p = present.p and calendar.d = present.d
where present.d is null
{% endtest %}
