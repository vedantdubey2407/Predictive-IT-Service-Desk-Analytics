-- Fact table: one row per incident.
-- Outcome fields come from the LAST event, creation-time fields from the FIRST event.
with first_ev as (select * from {{ ref('int_incident_first_event') }}),
     last_ev  as (select * from {{ ref('int_incident_last_event') }})

select
    l.incident_id,

    -- dimension keys (natural keys; missing values mapped to 'Unknown' so joins never drop rows)
    cast(l.opened_at as date)                                   as opened_date,
    coalesce(l.priority, 'Unknown')                             as priority,
    coalesce(l.category, 'Unknown')                             as category,
    coalesce(l.final_assignment_group, 'Unknown')               as assignment_group,
    coalesce(l.location, 'Unknown')                             as location,
    coalesce(l.contact_type, 'Unknown')                         as contact_type,

    -- creation-time context (from the first event)
    coalesce(f.initial_assignment_group, 'Unknown')             as initial_assignment_group,
    coalesce(f.priority, 'Unknown')                             as initial_priority,
    coalesce(f.category, 'Unknown')                             as initial_category,
    hour(l.opened_at)                                           as opened_hour,
    dayname(l.opened_at)                                        as opened_weekday,
    isodow(l.opened_at)                                         as opened_weekday_num,   -- 1 = Monday
    (isodow(l.opened_at) <= 5
       and hour(l.opened_at) >= {{ var('business_hour_start') }}
       and hour(l.opened_at) <  {{ var('business_hour_end') }}) as is_business_hours,

    -- timestamps
    l.opened_at,
    l.resolved_at,
    l.closed_at,
    l.resolved_at is not null                                   as is_resolved,

    -- resolution time; only when the timestamps are valid (otherwise NULL, see data_quality_issues)
    case when l.resolved_at >= l.opened_at
         then date_diff('second', l.opened_at, l.resolved_at) / 3600.0 end
                                                                as resolution_hours,

    -- SLA outcome (final event)
    l.made_sla,
    not l.made_sla                                              as sla_breached,

    -- process effort
    l.reassignment_count,
    l.reopen_count,
    l.sys_mod_count,
    l.event_count,
    l.reassignment_count > 0                                    as is_reassigned,

    -- FCR proxy: resolved with no reassignment and no reopen
    (l.resolved_at is not null and l.reassignment_count = 0 and l.reopen_count = 0)
                                                                as is_first_contact_resolution,

    l.final_state,
    l.closed_code,
    l.resolved_by,
    l.knowledge_used,
    l.linked_to_problem,
    cast(l.opened_at as date) between cast('{{ var("core_period_start") }}' as date)
                                  and cast('{{ var("core_period_end") }}' as date)
                                                                as is_core_period
from last_ev l
join first_ev f using (incident_id)
