-- Last event per incident = the final outcome.
-- made_sla is only finalised on the closing event, so it must be read from here.
select
    incident_id,
    sys_updated_at          as last_event_at,
    incident_state          as final_state,
    made_sla,
    reassignment_count,
    reopen_count,
    sys_mod_count,
    event_count,
    opened_at,
    resolved_at,
    closed_at,
    resolved_by,
    closed_code,
    contact_type,
    location,
    category,
    subcategory,
    symptom,
    impact,
    urgency,
    priority,
    priority_code,
    assignment_group        as final_assignment_group,
    assigned_to             as final_assigned_to,
    knowledge_used,
    problem_id is not null  as linked_to_problem
from {{ ref('int_incident_events_ordered') }}
where event_seq_desc = 1
