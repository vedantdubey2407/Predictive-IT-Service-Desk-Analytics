-- Workload per assignment group (the group holding the ticket when it closed).
-- Backlog figures are averaged over the core period (see dbt_project.yml vars).
with inc as (select * from {{ ref('fct_incidents') }}),
grp as (
    select
        assignment_group,
        count(*)                                                    as tickets,
        count(*) filter (where is_resolved)                         as resolved_tickets,
        round(avg(resolution_hours), 2)                             as mttr_hours,
        round(median(resolution_hours), 2)                          as median_resolution_hours,
        round(avg(case when sla_breached then 1.0 else 0.0 end), 4) as sla_breach_rate,
        round(avg(reassignment_count), 3)                           as avg_reassignments,
        round(avg(case when is_reassigned then 1.0 else 0.0 end), 4) as reassignment_rate,
        round(avg(case when is_first_contact_resolution then 1.0 else 0.0 end), 4) as fcr_rate
    from inc group by 1
),
core_days as (
    select date_day from {{ ref('dim_date') }} where is_core_period
),
daily_open as (   -- open tickets per group at the end of each core-period day
    select d.date_day, i.assignment_group, count(*) as open_incidents,
           avg(date_diff('second', i.opened_at, d.date_day + interval 1 day) / 86400.0) as avg_age_days
    from core_days d
    join inc i
      on i.opened_at < d.date_day + interval 1 day
     and coalesce(i.resolved_at, i.closed_at) >= d.date_day + interval 1 day
    group by 1, 2
),
backlog as (
    select g.assignment_group,
           -- average over ALL core days (days with zero open tickets count as 0)
           round(sum(coalesce(o.open_incidents, 0)) * 1.0 / (select count(*) from core_days), 2) as avg_open_backlog,
           max(o.open_incidents)                                                                  as peak_open_backlog,
           round(avg(o.avg_age_days), 2)                                                          as avg_backlog_age_days
    from (select distinct assignment_group from inc) g
    left join daily_open o using (assignment_group)
    group by 1
)
select
    grp.*,
    round(grp.tickets * 1.0 / sum(grp.tickets) over (), 4)  as share_of_tickets,
    rank() over (order by grp.tickets desc)                 as volume_rank,
    backlog.avg_open_backlog,
    coalesce(backlog.peak_open_backlog, 0)                  as peak_open_backlog,
    backlog.avg_backlog_age_days
from grp
join backlog using (assignment_group)
order by tickets desc
