-- Staging: one row per event (update) of an incident, cleaned and typed.
-- Raw file is read with all_varchar so that we control every conversion here.
with raw as (
    select *
    from read_csv('{{ var("raw_csv_path") }}', all_varchar = true, header = true)
)

select
    -- identifiers
    trim(number)                                          as incident_id,

    -- process state. '-100' is not a real ServiceNow state (5 rows): treat as missing,
    -- the rows are logged in data_quality_issues.
    case when trim(incident_state) = '-100' then null
         else trim(incident_state) end                    as incident_state,
    trim(incident_state) = '-100'                         as has_invalid_state,

    try_cast(active as boolean)                           as is_active,
    try_cast(reassignment_count as integer)               as reassignment_count,
    try_cast(reopen_count as integer)                     as reopen_count,
    try_cast(sys_mod_count as integer)                    as sys_mod_count,
    try_cast(made_sla as boolean)                         as made_sla,

    -- people (anonymised ids)
    {{ null_if_q('caller_id') }}                          as caller_id,
    {{ null_if_q('opened_by') }}                          as opened_by,
    {{ null_if_q('sys_created_by') }}                     as sys_created_by,
    {{ null_if_q('sys_updated_by') }}                     as sys_updated_by,
    {{ null_if_q('assigned_to') }}                        as assigned_to,
    {{ null_if_q('resolved_by') }}                        as resolved_by,

    -- timestamps (day-first in the raw file)
    {{ parse_ts('opened_at') }}                           as opened_at,
    {{ parse_ts('sys_created_at') }}                      as sys_created_at,
    {{ parse_ts('sys_updated_at') }}                      as sys_updated_at,
    {{ parse_ts('resolved_at') }}                         as resolved_at,
    {{ parse_ts('closed_at') }}                           as closed_at,

    -- descriptive attributes
    {{ null_if_q('contact_type') }}                       as contact_type,
    {{ null_if_q('location') }}                           as location,
    {{ null_if_q('category') }}                           as category,
    {{ null_if_q('subcategory') }}                        as subcategory,
    {{ null_if_q('u_symptom') }}                          as symptom,
    {{ null_if_q('cmdb_ci') }}                            as cmdb_ci,
    {{ null_if_q('impact') }}                             as impact,
    {{ leading_code('impact') }}                          as impact_code,
    {{ null_if_q('urgency') }}                            as urgency,
    {{ leading_code('urgency') }}                         as urgency_code,
    {{ null_if_q('priority') }}                           as priority,
    {{ leading_code('priority') }}                        as priority_code,
    {{ null_if_q('assignment_group') }}                   as assignment_group,
    try_cast(knowledge as boolean)                        as knowledge_used,
    try_cast(u_priority_confirmation as boolean)          as priority_confirmed,
    {{ null_if_q('notify') }}                             as notify,
    {{ null_if_q('problem_id') }}                         as problem_id,
    {{ null_if_q('rfc') }}                                as rfc,
    {{ null_if_q('vendor') }}                             as vendor,
    {{ null_if_q('caused_by') }}                          as caused_by,
    {{ null_if_q('closed_code') }}                        as closed_code

from raw
