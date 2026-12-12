{{
    config(
        materialized='table'
    )
}}

with bronze_sales as (
    select * from {{ ref('brnz_sales_orders') }}
),

bronze_products as (
    select * from {{ ref('brnz_products') }}
),

bronze_customers as (
    select * from {{ ref('brnz_customers') }}
),

cleaned as (
    select
        s.sales_order_id,
        s.order_detail_id,
        s.order_date,
        s.due_date,
        s.ship_date,
        s.status,
        case
            when s.online_order_flag = 1 then 'Online'
            else 'Offline'
        end as order_channel,
        s.sales_order_number,
        s.purchase_order_number,
        s.customer_id,
        -- Loại khách hàng lấy từ bronze customers: đại lý (có StoreID) hay cá nhân
        case
            when c.CustomerID is null then 'Unknown'
            when c.StoreID is not null then 'Store'
            else 'Individual'
        end as customer_type,
        s.sales_person_id,
        s.territory_id,
        s.product_id,
        -- Thuộc tính sản phẩm lấy từ bronze products
        p.ProductName as product_name,
        coalesce(p.SubcategoryName, 'Uncategorized') as subcategory_name,
        p.ProductCategoryID as category_id,
        s.order_qty,
        s.unit_price,
        s.unit_price_discount,
        s.line_total,
        -- Calculated fields
        s.unit_price * s.order_qty as gross_amount,
        s.line_total / nullif(s.order_qty, 0) as effective_unit_price,
        case
            when s.unit_price_discount > 0 then 1
            else 0
        end as has_discount
    from bronze_sales as s
    left join bronze_products as p
        on s.product_id = p.ProductID
    left join bronze_customers as c
        on s.customer_id = c.CustomerID
    where
        s.order_qty > 0
        and s.unit_price >= 0
)

select * from cleaned
