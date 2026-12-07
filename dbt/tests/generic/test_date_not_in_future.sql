{% test date_not_in_future(model, column_name) %}
-- Lỗi nếu ngày nằm ở tương lai so với thời điểm chạy test.
select {{ column_name }} as invalid_date
from {{ model }}
where {{ column_name }} > getdate()
{% endtest %}