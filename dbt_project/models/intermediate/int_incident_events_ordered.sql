-- Numbers each incident's events in time order (ties broken by sys_mod_count),
-- both forwards (1 = first event) and backwards (1 = last event).
select
    *,
    row_number() over (partition by incident_id
                       order by sys_updated_at asc,  sys_mod_count asc)  as event_seq,
    row_number() over (partition by incident_id
                       order by sys_updated_at desc, sys_mod_count desc) as event_seq_desc,
    count(*)     over (partition by incident_id)                         as event_count
from {{ ref('stg_incident_events') }}
