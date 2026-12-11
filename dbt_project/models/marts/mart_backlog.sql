-- Daily backlog: incidents that were open (opened, not yet resolved) at the END of each day,
-- and their average age. Incidents with no resolved_at are treated as open until closed_at.
with days as (
    select date_day, is_core_period from {{ ref('dim_date') }}
),
inc as (
    select incident_id, assignment_group, opened_at,
           coalesce(resolved_at, closed_at) as open_until
    from {{ ref('fct_incidents') }}
),
open_snap as (
    select d.date_day, d.is_core_period, i.incident_id,
           date_diff('second', i.opened_at, d.date_day + interval 1 day) / 86400.0 as age_days
    from days d
    join inc i
      on i.opened_at < d.date_day + interval 1 day      -- opened by end of day
     and i.open_until >= d.date_day + interval 1 day    -- still unresolved at end of day
)
select
    d.date_day,
    d.is_core_period,
    count(o.incident_id)                 as open_incidents,
    round(avg(o.age_days), 2)            as avg_age_days,
    round(median(o.age_days), 2)         as median_age_days
from days d
left join open_snap o using (date_day)
group by 1, 2
order by 1
