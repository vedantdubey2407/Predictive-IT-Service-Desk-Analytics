{# Parse ServiceNow day-first timestamps like '29/2/2016 01:16'. '?' and bad values become NULL. #}
{% macro parse_ts(col) -%}
    try_strptime(nullif(trim({{ col }}), '?'), '%d/%m/%Y %H:%M')
{%- endmacro %}

{# Turn the '?' missing marker into a real NULL #}
{% macro null_if_q(col) -%}
    nullif(trim({{ col }}), '?')
{%- endmacro %}

{# '3 - Moderate' -> 3 #}
{% macro leading_code(col) -%}
    try_cast(split_part(nullif(trim({{ col }}), '?'), ' - ', 1) AS INTEGER)
{%- endmacro %}
