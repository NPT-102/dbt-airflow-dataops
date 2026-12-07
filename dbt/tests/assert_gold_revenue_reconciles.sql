-- Đối soát: tổng doanh thu ở gold phải khớp tổng line_total ở silver (sai số < 1).
with gold as (
    select sum(total_revenue) as revenue from {{ ref('gld_sales_summary') }}
),

silver as (
    select sum(line_total) as revenue from {{ ref('slvr_sales_orders') }}
)

select
    gold.revenue as gold_revenue,
    silver.revenue as silver_revenue
from gold
cross join silver
where abs(gold.revenue - silver.revenue) > 1