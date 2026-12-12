{% test valid_date_range(model, column_name, min_date, max_date=none) %}
-- Lỗi nếu ngày nằm ngoài khoảng [min_date, max_date].
select {{ column_name }} as invalid_date
from {{ model }}
where {{ column_name }} < cast('{{ min_date }}' as date)
{% if max_date %}
    or {{ column_name }} > cast('{{ max_date }}' as date)
{% endif %}
{% endtest %}