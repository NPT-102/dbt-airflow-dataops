{% test not_before(model, column_name, earlier_column) %}
-- Lỗi nếu column_name xảy ra TRƯỚC earlier_column (vd: ship_date trước order_date).
select {{ column_name }}, {{ earlier_column }}
from {{ model }}
where {{ column_name }} < {{ earlier_column }}
{% endtest %}