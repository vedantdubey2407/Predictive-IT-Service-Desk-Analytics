-- First event per incident = what the service desk knew when the ticket was created.
-- Only these columns are safe to use as early-warning model features.
-- NOTE: resolved_at / closed_at / made_sla are deliberately NOT selected here:
-- in the raw log they are back-filled with final values on every row (leakage).
select
    incident_id,
    opened_at,
    sys_updated_at          as first_event_at,
    incident_state          as initial_state,
    contact_type,
    location,
    category,
    subcategory,
    symptom,
    impact,
    impact_code,
    urgency,
    urgency_code,
    priority,
    priority_code,
    assignment_group        as initial_assignment_group,
    assigned_to             as initial_assigned_to,
    knowledge_used,
    priority_confirmed,
    opened_by,
    caller_id
from {{ ref('int_incident_events_ordered') }}
where event_seq = 1
