-- Daily KPIs.
--   tickets_opened, sla_breached, sla_breach_rate  -> by the day the ticket was OPENED
--   tickets_resolved, mttr_hours, median_hours      -> by the day the ticket was RESOLVED
with opened as (
    select opened_date as date_day,
           count(*)                                         as tickets_opened,
           count(*) filter (where sla_breached)             as sla_breached,
           count(*) filter (where is_reassigned)            as reassigned,
           count(*) filter (where is_first_contact_resolution) as fcr_tickets
    from {{ ref('fct_incidents') }}
    group by 1
),
resolved as (
    select cast(resolved_at as date) as date_day,
           count(*)                         as tickets_resolved,
           avg(resolution_hours)            as mttr_hours,
           median(resolution_hours)         as median_resolution_hours
    from {{ ref('fct_incidents') }}
    where resolution_hours is not null
    group by 1
)
select
    d.date_day,
    d.weekday_name,
    d.is_weekend,
    d.is_core_period,
    coalesce(o.tickets_opened, 0)                               as tickets_opened,
    coalesce(o.sla_breached, 0)                                 as sla_breached,
    round(o.sla_breached * 1.0 / nullif(o.tickets_opened, 0), 4) as sla_breach_rate,
    coalesce(o.reassigned, 0)                                   as reassigned,
    coalesce(o.fcr_tickets, 0)                                  as fcr_tickets,
    coalesce(r.tickets_resolved, 0)                             as tickets_resolved,
    round(r.mttr_hours, 2)                                      as mttr_hours,
    round(r.median_resolution_hours, 2)                         as median_resolution_hours,
    b.open_incidents                                            as backlog_open_incidents,
    b.avg_age_days                                              as backlog_avg_age_days
from {{ ref('dim_date') }} d
left join opened   o using (date_day)
left join resolved r using (date_day)
left join {{ ref('mart_backlog') }} b using (date_day)
order by 1
