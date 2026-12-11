-- Dimension: location. One row per distinct value in the fact table ('Unknown' = missing).
select distinct
    location

from {{ ref('fct_incidents') }}
