-- Dimension: priority. One row per distinct value in the fact table ('Unknown' = missing).
select distinct
    priority
    , case when priority = 'Unknown' then null else try_cast(split_part(priority, ' - ', 1) as integer) end as priority_code
    , case when priority = 'Unknown' then 'Unknown' else split_part(priority, ' - ', 2) end as priority_label
from {{ ref('fct_incidents') }}
