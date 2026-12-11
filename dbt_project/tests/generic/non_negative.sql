{# Generic test: column must be >= 0 when present (NULLs are allowed). #}
{% test non_negative(model, column_name) %}
select *
from {{ model }}
where {{ column_name }} < 0
{% endtest %}
