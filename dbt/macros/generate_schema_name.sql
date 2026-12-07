{% macro generate_schema_name(custom_schema_name, node) -%}
    {#- Ghép schema của target với schema tùy chỉnh: dev_bronze, prod_gold, ci_silver... -#}
    {%- if custom_schema_name is none -%}
        {{ target.schema }}
    {%- else -%}
        {{ target.schema }}_{{ custom_schema_name | trim }}
    {%- endif -%}
{%- endmacro %}
