# Kiến trúc hệ thống

![Architecture](architecture.png)

## 1. Luồng dữ liệu

```mermaid
flowchart LR
    subgraph SRC[SQL Server - AdventureWorks2014]
        S1[Sales.SalesOrderHeader<br/>Sales.SalesOrderDetail<br/>Sales.Customer]
        S2[Production.Product<br/>Production.ProductSubcategory]
        S3[Person.Person]
    end
    subgraph DBT[dbt project]
        B[Bronze - views<br/>brnz_customers<br/>brnz_products<br/>brnz_sales_orders]
        SV[Silver - tables<br/>slvr_customers<br/>slvr_products<br/>slvr_sales_orders]
        G[Gold - columnstore tables<br/>gld_customer_metrics<br/>gld_product_performance<br/>gld_sales_summary]
        B --> SV --> G
    end
    S1 & S2 & S3 -->|source + freshness| B
    AF[Airflow DAG dbt_transform<br/>@daily, retries, alerts] -. docker exec dbt .-> DBT
    PG[(PostgreSQL<br/>Airflow metadata)] --- AF
```

Lineage chi tiết từng cột/model: dbt docs (https://npt-102.github.io/dbt-airflow-dataops/ → nút lineage góc phải dưới).

## 2. Luồng CI/CD

```mermaid
flowchart LR
    F[feature/*] -->|PR + CI| D[develop]
    D -->|PR + CI| S[staging]
    S -->|PR + CI| M[main]
    D -->|deploy.yml| E1[development<br/>target dev → dev_*]
    S -->|deploy.yml| E2[staging<br/>target test → test_*]
    M -->|deploy.yml| E3[production<br/>target prod → prod_*]
    E3 -->|thành công| T[tag prod-deploy-N<br/>+ GitHub Pages docs]
    E3 -->|lỗi| R[rollback tự động<br/>về tag trước]
```

## 3. Thành phần

| Thành phần | Vai trò | Ghi chú |
|---|---|---|
| `sqlserver` (container) | Kho dữ liệu, chứa nguồn và mọi schema dbt | SQL Server 2019, cổng 1433 |
| `postgres` | Metadata của Airflow | |
| `airflow-webserver`, `airflow-scheduler` | Giao diện và lập lịch DAG | Mount `docker.sock` để `docker exec` vào container dbt |
| `dbt` (container) | Chạy dbt-core 1.8.7 + dbt-sqlserver | Mount thư mục `dbt/` |
| GitHub Actions | CI cho PR, deploy theo nhánh, rollback, báo cáo | SQL Server 2022 tạm trong runner (composite action `setup-dbt-sqlserver`) |
| GitHub Pages | Trang dbt docs + lineage của production | Xuất bản bởi job `publish-lineage` |

## 4. Quyết định kỹ thuật

| Quyết định | Lý do |
|---|---|
| Bronze = view, Silver/Gold = table | Bronze luôn đọc dữ liệu mới nhất, không tốn chỗ; Silver/Gold đọc nhanh cho báo cáo |
| Gold = clustered columnstore (`as_columnstore=true`) | Nén theo cột, phù hợp truy vấn tổng hợp; benchmark trong [PERFORMANCE.md](PERFORMANCE.md) |
| Schema `<target>_<layer>` (macro `generate_schema_name`) | dbt-sqlserver 1.8 mặc định dùng nguyên tên `bronze/silver/gold`, khiến dev và prod ghi đè lên nhau; macro tách riêng từng môi trường |
| `profiles.yml` đọc biến môi trường | Một file dùng cho máy local (mặc định) và CI/CD (biến `DBT_*`), không lộ mật khẩu thật |
| SQL Server tạm trong CI | Mỗi PR được test trên database thật, sạch, không ảnh hưởng dev/prod |
| `--indirect-selection buildable` trong DAG | Test đối soát gold↔silver chỉ chạy ở bước gold khi cả hai bảng đã có |
| Tag `prod-deploy-N` | Mốc an toàn để rollback tự động hoặc bằng tay |
| Freshness `warn_after` thật, `error_after` lớn | Dữ liệu mẫu dừng ở 2014: vẫn thấy cảnh báo nhưng không chặn pipeline |
