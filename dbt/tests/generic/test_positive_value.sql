{% test positive_value(model, column_name, allow_zero=false) %}
-- Lỗi nếu có giá trị âm (hoặc bằng 0 khi allow_zero=false). NULL được bỏ qua.
select {{ column_name }} as invalid_value
from {{ model }}
where {{ column_name }} {{ '<' if allow_zero else '<=' }} 0
{% endtest %}