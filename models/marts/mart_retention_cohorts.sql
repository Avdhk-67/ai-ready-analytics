-- Grain: first-order month. A customer is "measurable" once 30 days have passed since their
-- first order. The repeat rate is only shown for cohorts where EVERY customer is measurable;
-- otherwise a half-observed cohort (e.g. only 1 March) would look artificially good or bad.
select
    cohort_month,
    count(*)                                                       as customers,
    count(*) filter (where has_full_30d_window)                    as measurable_customers,
    count(*) filter (where repeated_within_30d)                    as repeat_30d_customers,
    case when count(*) = count(*) filter (where has_full_30d_window)
         then count(*) filter (where repeated_within_30d) * 1.0 / count(*)
    end                                                            as repeat_30d_rate
from {{ ref('dim_customers') }}
group by 1
