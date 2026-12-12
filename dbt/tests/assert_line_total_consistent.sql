-- Quy tắc nghiệp vụ: line_total = unit_price * (1 - unit_price_discount) * order_qty
-- Cho phép sai số làm tròn 0.01. Test PASS khi câu query trả về 0 dòng.
select
    sales_order_id,
    order_detail_id,
    line_total,
    unit_price * (1 - unit_price_discount) * order_qty as expected_line_total
from {{ ref('slvr_sales_orders') }}
where abs(line_total - unit_price * (1 - unit_price_discount) * order_qty) > 0.01