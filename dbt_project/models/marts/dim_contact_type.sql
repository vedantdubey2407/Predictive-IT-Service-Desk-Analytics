-- Dimension: contact_type. One row per distinct value in the fact table ('Unknown' = missing).
select distinct
    contact_type

from {{ ref('fct_incidents') }}
