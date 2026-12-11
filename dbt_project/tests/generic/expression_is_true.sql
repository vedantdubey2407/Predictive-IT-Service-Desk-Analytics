{# Generic test: fails for every row where the SQL expression is not true.
   Usage in YAML:  - expression_is_true: {expression: "resolution_hours >= 0"} #}
{% test expression_is_true(model, expression, column_name=None) %}
select *
from {{ model }}
where not ({{ expression }})
{% endtest %}
