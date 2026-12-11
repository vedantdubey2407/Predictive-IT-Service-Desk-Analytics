-- Dimension: category. One row per distinct value in the fact table ('Unknown' = missing).
select distinct
    category

from {{ ref('fct_incidents') }}
