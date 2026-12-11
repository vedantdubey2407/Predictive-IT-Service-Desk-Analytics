-- Dimension: assignment group (support team). Includes groups that only appear as the
-- initial group, so both the final and initial group columns can join to it.
select assignment_group from {{ ref('fct_incidents') }}
union
select initial_assignment_group from {{ ref('fct_incidents') }}
