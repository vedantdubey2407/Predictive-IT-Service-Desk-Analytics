-- Log of every data-quality rule violation found in the raw log.
-- One row per (record, rule). `action` says what the pipeline does with it.
with ev as (select * from {{ ref('int_incident_events_ordered') }}),
     inc as (select * from {{ ref('fct_incidents') }}),
     first_ev as (select * from ev where event_seq = 1)

select incident_id, 'event' as grain, 'invalid_incident_state' as rule,
       'incident_state = -100 (not a valid ServiceNow state)' as detail,
       'state set to NULL; event kept' as action
from ev where has_invalid_state

union all
select incident_id, 'incident', 'missing_resolved_at',
       'closed without a resolved_at timestamp',
       'excluded from MTTR, FCR counts as not resolved'
from inc where resolved_at is null

union all
select incident_id, 'incident', 'resolved_before_opened',
       'resolved_at earlier than opened_at',
       'resolution_hours set to NULL (excluded from MTTR)'
from inc where resolved_at < opened_at

union all
select incident_id, 'incident', 'missing_final_assignment_group',
       'no assignment group on the final event',
       'grouped as Unknown'
from inc where assignment_group = 'Unknown'

union all
select incident_id, 'incident', 'missing_category',
       'no category on the final event',
       'grouped as Unknown'
from inc where category = 'Unknown'

union all
select incident_id, 'incident', 'incomplete_event_history',
       'first logged event has sys_mod_count > 0 (earlier updates missing from the log)',
       'kept; first logged event used as creation snapshot'
from first_ev where sys_mod_count > 0

union all
select incident_id, 'incident', 'opened_outside_core_period',
       'opened outside Mar-May 2016, when the log is sparse',
       'kept; flagged with is_core_period = false'
from inc where not is_core_period
