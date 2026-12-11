-- Calendar dimension covering every day from the first opened date to the last closed date.
-- (Hour-of-day and business-hours flags live on the fact, because they depend on the time.)
with bounds as (
    select min(cast(opened_at as date)) as d0, max(cast(closed_at as date)) as d1
    from {{ ref('fct_incidents') }}
)
select
    cast(d as date)                                  as date_day,
    year(d)                                          as year,
    month(d)                                         as month,
    monthname(d)                                     as month_name,
    strftime(d, '%Y-%m')                             as year_month,
    week(d)                                          as iso_week,
    isodow(d)                                        as weekday_num,   -- 1 = Monday
    dayname(d)                                       as weekday_name,
    isodow(d) >= 6                                   as is_weekend,
    cast(d as date) between cast('{{ var("core_period_start") }}' as date)
                        and cast('{{ var("core_period_end") }}' as date) as is_core_period
from bounds, generate_series(bounds.d0, bounds.d1, interval 1 day) as t(d)
