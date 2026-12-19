# DataOps Pipeline: dbt + Airflow + SQL Server + GitHub Actions

[![CI](https://github.com/NPT-102/dbt-airflow-dataops/actions/workflows/ci.yml/badge.svg?branch=develop)](https://github.com/NPT-102/dbt-airflow-dataops/actions/workflows/ci.yml)
[![Deploy (production)](https://github.com/NPT-102/dbt-airflow-dataops/actions/workflows/deploy.yml/badge.svg?branch=main)](https://github.com/NPT-102/dbt-airflow-dataops/actions/workflows/deploy.yml?query=branch%3Amain)
[![Deploy (staging)](https://github.com/NPT-102/dbt-airflow-dataops/actions/workflows/deploy.yml/badge.svg?branch=staging)](https://github.com/NPT-102/dbt-airflow-dataops/actions/workflows/deploy.yml?query=branch%3Astaging)
[![Deploy (development)](https://github.com/NPT-102/dbt-airflow-dataops/actions/workflows/deploy.yml/badge.svg?branch=develop)](https://github.com/NPT-102/dbt-airflow-dataops/actions/workflows/deploy.yml?query=branch%3Adevelop)

📊 **dbt docs + lineage tương tác (bản production):** https://npt-102.github.io/dbt-airflow-dataops/

📄 **Báo cáo (PDF, 148 trang):** [docs/report/BaoCao_DataOps_dbt_Airflow.pdf](docs/report/BaoCao_DataOps_dbt_Airflow.pdf)

🖥️ **Slide thuyết trình (PDF, 18 slide):** [docs/presentation/Slides_DataOps_dbt_Airflow.pdf](docs/presentation/Slides_DataOps_dbt_Airflow.pdf)

🎬 **Video demo (09:21):** [Xem bản có phụ đề tiếng Việt](docs/demo/output/demo_dataops_vi.mp4)

🎬 **Kịch bản video demo:** [docs/demo/KICH_BAN_VIDEO_DEMO.md](docs/demo/KICH_BAN_VIDEO_DEMO.md)

Hai file PDF được lưu bằng Git LFS: xem hoặc tải trực tiếp trên GitHub; khi clone cần cài `git lfs`.

## Mục lục
1. [Tổng quan](#1-tổng-quan)
2. [Kiến trúc](#2-kiến-trúc)
3. [Cài đặt cho người mới (< 30 phút)](#3-cài-đặt-cho-người-mới--30-phút)
4. [Chạy pipeline](#4-chạy-pipeline)
5. [Data models](#5-data-models)
6. [Testing](#6-testing)
7. [CI/CD và quy trình deploy](#7-cicd-và-quy-trình-deploy)
8. [Monitoring](#8-monitoring)
9. [Bonus](#9-bonus)
10. [Troubleshooting](#10-troubleshooting)
11. [Cấu trúc thư mục](#11-cấu-trúc-thư-mục)
12. [Thành viên](#12-thành-viên)
13. [Sử dụng AI](#13-sử-dụng-ai)

## 1. Tổng quan

Pipeline biến đổi dữ liệu bán hàng mẫu **AdventureWorks2014** (SQL Server) theo kiến trúc
**Medallion Bronze → Silver → Gold** bằng **dbt**, được **Airflow** điều phối chạy hằng ngày,
và được **GitHub Actions** kiểm tra (CI) và triển khai tự động (CD) lên 3 môi trường
development / staging / production, có health check và rollback.

| Thành phần | Công nghệ |
|---|---|
| Kho dữ liệu | SQL Server 2019 (Docker), database AdventureWorks2014 |
| Biến đổi dữ liệu | dbt-core 1.8.7 + dbt-sqlserver 1.8.7, package dbt_utils |
| Điều phối | Apache Airflow 2.7.1 (metadata trên PostgreSQL) |
| CI/CD | GitHub Actions (SQL Server 2022 tạm thời trong runner) |
| Chất lượng code | sqlfluff (T-SQL), black, flake8, Conventional Commits |

## 2. Kiến trúc

![Architecture](docs/architecture.png)

- **Bronze (view):** đọc nguyên dạng từ 6 bảng nguồn, có source freshness.
- **Silver (table):** làm sạch, đổi tên cột snake_case, nối nhiều model bronze (`slvr_sales_orders` = dòng đơn + sản phẩm + khách hàng), thêm cột tính toán (`order_channel`, `customer_type`, `has_discount`...).
- **Gold (table, clustered columnstore):** số liệu tổng hợp cho báo cáo: khách hàng, sản phẩm, doanh thu theo ngày.
- **Airflow** chạy dbt trong container `dbt` bằng `docker exec`, theo từng tầng, test ngay sau mỗi tầng.
- **GitHub Actions** dựng SQL Server tạm, restore AdventureWorks, rồi chạy dbt thật trên đó cho mỗi PR và mỗi lần deploy.

Chi tiết: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## 3. Cài đặt cho người mới (< 30 phút)

**Cần có:** Windows 10/11 + Docker Desktop (WSL2), Git, VS Code (extension *SQL Server (mssql)*), Python 3.11+ (chỉ để chạy linter).
Cổng **1433** và **8080** phải trống (nếu máy có SQL Server cài sẵn: `Stop-Service MSSQLSERVER -Force`).

```powershell
git clone https://github.com/NPT-102/dbt-airflow-dataops.git C:\Projects\dbt_airflow_project
cd C:\Projects\dbt_airflow_project
docker compose build
docker compose up -d
docker compose ps        # phải có 5 service: sqlserver, postgres, airflow-webserver, airflow-scheduler, dbt
```

Restore database và tạo login cho dbt (chỉ làm lần đầu):

```powershell
docker compose exec sqlserver /tmp/restore_db.sh
docker compose exec sqlserver /opt/mssql-tools/bin/sqlcmd -S localhost -U sa -P "YourStrong@Passw0rd" -Q "CREATE LOGIN imrandbtnew WITH PASSWORD = 'Imran@12345'; USE AdventureWorks2014; CREATE USER imrandbtnew FOR LOGIN imrandbtnew; ALTER ROLE db_owner ADD MEMBER imrandbtnew;"
```

Kiểm tra dbt:

```powershell
docker compose exec dbt dbt deps
docker compose exec dbt dbt debug     # All checks passed!
docker compose exec dbt dbt build     # PASS=87 WARN=0 ERROR=0
```

Công cụ lint trên máy (tùy chọn):

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-dev.txt
.\.venv\Scripts\python -m sqlfluff lint dbt/models
.\.venv\Scripts\python -m black --check airflow/dags
.\.venv\Scripts\python -m flake8 airflow/dags
```

> Windows bật *Smart App Control* sẽ chặn các file `.exe` trong `.venv\Scripts`, nên luôn gọi qua `python -m <tool>`.

Kết nối VS Code: Server `localhost,1433`, Database `AdventureWorks2014`, SQL Login `sa` / `YourStrong@Passw0rd`, Trust server certificate = Yes.

## 4. Chạy pipeline

| Cách | Lệnh / thao tác |
|---|---|
| Airflow (chuẩn) | http://localhost:8080 (admin/admin) → DAG `dbt_transform` → ▶ Trigger DAG |
| dbt bằng tay | `docker compose exec dbt dbt build` |
| Một model và các model phía sau | `docker compose exec dbt dbt build --select slvr_sales_orders+` |
| Kiểm tra độ mới dữ liệu | `docker compose exec dbt dbt source freshness` |
| Xem docs + lineage trên máy | `docker compose exec dbt dbt docs generate` rồi `python -m http.server 8081 --directory dbt\target` → http://localhost:8081 |

**DAG `dbt_transform`** (`airflow/dags/dbt_dag.py`):

```
dbt_deps → source_freshness → [bronze: run → test] → [silver: run → test] → [gold: run → test] → dbt_docs_generate
```

| Yêu cầu | Cách làm trong DAG |
|---|---|
| Đúng thứ tự | 3 TaskGroup theo tầng, tầng sau chỉ chạy khi test tầng trước qua |
| Lịch | `@daily`, `catchup=False`, `max_active_runs=1` |
| Retry | `retries=2`, `retry_delay=2 phút`, `retry_exponential_backoff=True` |
| Timeout | `execution_timeout=30 phút` mỗi task, `dagrun_timeout=2 giờ` |
| Cảnh báo lỗi | `on_failure_callback=notify_failure`: ghi log ERROR + gửi Slack nếu có Variable `slack_webhook_url` |
| Tài liệu | `doc_md` hiển thị trong Airflow UI (DAG Docs) |
| Test gold đúng lúc | `--indirect-selection buildable`: test đối soát gold↔silver chỉ chạy khi cả hai bảng đã build |

## 5. Data models

| Model | Tầng | Materialization | Số dòng | Mô tả |
|---|---|---|---:|---|
| `brnz_customers` | bronze | view | 19,820 | Customer + Person (họ tên) |
| `brnz_products` | bronze | view | 504 | Product + ProductSubcategory |
| `brnz_sales_orders` | bronze | view | 121,317 | SalesOrderHeader + SalesOrderDetail |
| `slvr_customers` | silver | table | 19,820 | Làm sạch, `full_name`, thay NULL |
| `slvr_products` | silver | table | 504 | Giá trị mặc định, `is_discontinued` |
| `slvr_sales_orders` | silver | table | 121,317 | Nối `brnz_sales_orders` + `brnz_products` + `brnz_customers`; `order_channel`, `customer_type`, `product_name`, `gross_amount`, `has_discount`, bỏ dòng `order_qty <= 0` |
| `gld_customer_metrics` | gold | table (columnstore) | 19,820 | Số đơn, doanh thu, **giá trị trung bình mỗi đơn** |
| `gld_product_performance` | gold | table (columnstore) | 504 | Doanh thu, lợi nhuận, biên lợi nhuận theo sản phẩm |
| `gld_sales_summary` | gold | table (columnstore) | 1,124 | Doanh thu, giá trị trung bình mỗi đơn (`avg_order_value`), số đơn online/offline theo ngày |

Mọi cột của mọi model đều có mô tả (xem dbt docs). Hai lỗi logic của bản gốc đã được sửa:
`avg_order_value` và `orders_with_discount` / `online_orders` / `offline_orders` trước đây tính theo **dòng hàng**, nay tính theo **đơn hàng** (`count(distinct sales_order_id)`).

Schema theo môi trường: `<target>_<layer>`, ví dụ `dev_gold`, `test_gold`, `prod_gold` (macro `dbt/macros/generate_schema_name.sql`).

## 6. Testing

Tổng cộng **78 test + 6 source freshness**, chạy trong CI cho mọi PR, sau mỗi tầng trong Airflow và trong mỗi lần deploy.

| Loại test | Số lượng | Ví dụ | Mục đích |
|---|---:|---|---|
| Source freshness | 6 nguồn | `adventureworks.SalesOrderHeader` (warn > 24h) | Phát hiện nguồn không cập nhật |
| `not_null` | 32 | `slvr_sales_orders.order_date`, `slvr_sales_orders.product_name` (nối được sản phẩm) | Trường bắt buộc |
| `unique` | 16 | `gld_customer_metrics.customer_id` | Toàn vẹn khóa chính |
| `relationships` | 3 | `slvr_sales_orders.customer_id → slvr_customers` | Toàn vẹn khóa ngoại |
| `accepted_values` | 6 | `order_channel ∈ {Online, Offline}`, `customer_type ∈ {Individual, Store}` | Miền giá trị hợp lệ |
| `dbt_utils.unique_combination_of_columns` | 2 | `(sales_order_id, order_detail_id)` | Khóa ghép |
| Custom generic `positive_value` | 11 | `order_qty > 0`, `unit_price >= 0` | Không có số âm |
| Custom generic `not_before` | 3 | `ship_date >= order_date` | Thứ tự thời gian |
| Custom generic `date_not_in_future` | 2 | `order_date <= hôm nay` | Không có ngày tương lai |
| Custom generic `valid_date_range` | 1 | `order_date >= 2005-01-01` | Khoảng ngày hợp lệ |
| Singular `assert_line_total_consistent` | 1 | `line_total = unit_price × (1 − discount) × qty` | Quy tắc nghiệp vụ |
| Singular `assert_gold_revenue_reconciles` | 1 | tổng doanh thu gold = silver | Đối soát giữa các tầng |

**Freshness với dữ liệu tĩnh:** AdventureWorks dừng ở năm 2014 nên freshness luôn ra **WARN**
(`warn_after` theo SLA thật: 24 giờ / 7 ngày). `error_after` đặt 10000 ngày để pipeline học tập không bị chặn;
trong production thật sẽ đặt `error_after = 48 giờ`.

Code test: `dbt/tests/generic/*.sql` (4 custom generic), `dbt/tests/*.sql` (2 singular), `dbt/models/*/schema.yml`.

## 7. CI/CD và quy trình deploy

**Luồng nhánh**

```
feature/*  ──PR──▶  develop  ──PR──▶  staging  ──PR──▶  main
               (deploy dev_*)    (deploy test_*)   (deploy prod_* + tag + Pages)
```

| Workflow | Khi nào chạy | Làm gì |
|---|---|---|
| `ci.yml` | PR vào develop/staging/main, push lên `feature/**` | PR title (Conventional Commits), file > 5 MB, merge conflict, black + flake8, sqlfluff, dựng SQL Server tạm → dbt debug/compile/freshness/**build**/docs, **bot comment kết quả dbt vào PR**, upload artifact |
| `deploy.yml` | Merge vào develop / staging / main | Pre-check (debug, parse, compile) → freshness → `dbt run` → `dbt test` → health check bảng gold → docs → summary, comment lên commit, Slack (nếu có), log artifact 30 ngày. `main`: tag `prod-deploy-N`, **rollback tự động** khi lỗi, xuất bản dbt docs lên GitHub Pages |
| `rollback.yml` | Chạy tay | Quay về tag `prod-deploy-*` chỉ định (hoặc gần nhất) cho prod/test/dev |
| `deployment-report.yml` | Thứ Hai hằng tuần + chạy tay | Bảng lịch sử và tỉ lệ deploy thành công theo môi trường |

**Môi trường**

| GitHub Environment | Nhánh | dbt target | Schema |
|---|---|---|---|
| development | `develop` | `dev` | `dev_bronze/silver/gold` |
| staging | `staging` | `test` | `test_bronze/silver/gold` |
| production | `main` | `prod` | `prod_bronze/silver/gold` |
| (CI) | mọi PR | `ci` | `ci_*` trên SQL Server tạm |

Bảo vệ nhánh: `develop`, `staging`, `main` yêu cầu PR và 4 check CI xanh (PR validation, Lint Python, Lint SQL, dbt compile + test).

**Rollback:** tự động trên production khi bất kỳ bước nào lỗi; bằng tay qua *Actions → Rollback → Run workflow*.
Quy trình chi tiết, cách xử lý sự cố: [docs/RUNBOOK.md](docs/RUNBOOK.md).

## 8. Monitoring

- **GitHub Actions:** badge ở đầu trang, Summary của từng lần deploy (môi trường, commit, kết quả, log dbt).
- **Lịch sử deploy:** tab *Deployments* của repo (theo môi trường) và tag `prod-deploy-*`.
- **Tỉ lệ thành công:** workflow *Deployment report* (bảng theo môi trường + 10 lần deploy gần nhất).
- **Thông báo:** comment tự động lên commit, comment kết quả dbt lên PR, Slack (secret `SLACK_WEBHOOK_URL`).
- **Airflow:** Grid/Graph view, log từng lần thử (retry), callback `notify_failure`.

## 9. Bonus

| Bonus | Nội dung | Bằng chứng |
|---|---|---|
| Data Lineage Visualization | dbt docs + lineage tương tác tự xuất bản lên GitHub Pages sau mỗi lần deploy production | https://npt-102.github.io/dbt-airflow-dataops/ |
| Multi-environment Setup | 3 môi trường dev / test (staging) / prod, mỗi môi trường một nhánh, một dbt target, một bộ schema | Mục 7, tab Deployments |
| Performance Optimization | Benchmark có số liệu: gold table nhanh hơn trên 15 lần (17–47 lần qua các lần đo) so với tính từ view; columnstore đọc ít hơn ~20–125 lần trang dữ liệu và nhỏ hơn 85–90% | [docs/PERFORMANCE.md](docs/PERFORMANCE.md), `scripts/benchmark_gold.py` |
| Innovation: dbt PR bot | CI tự comment (và cập nhật) bảng kết quả `dbt build` vào PR: từng model, thời gian, test lỗi, file thay đổi | `scripts/dbt_pr_report.py`, comment trong các PR |

## 10. Troubleshooting

| Lỗi | Nguyên nhân | Cách sửa |
|---|---|---|
| `failed to connect to the docker API` | Docker Desktop chưa chạy | Mở Docker Desktop, đợi *Engine running* |
| `port is already allocated` (1433/8080) | SQL Server trên Windows hoặc app khác giữ cổng | `Stop-Service MSSQLSERVER -Force` (thêm `SQLSERVERAGENT` nếu báo dependent services) |
| DAG lỗi `No such container: dbt_airflow_project-dbt-1` | Tên project compose khác | Dòng đầu `docker-compose.yml` phải là `name: dbt_airflow_project` |
| `\r: command not found` khi restore | File `.sh` bị đổi sang CRLF | `.gitattributes` đã ép LF; clone lại hoặc đổi CRLF → LF trong VS Code |
| `Login failed for user 'imrandbtnew'` | Chưa tạo login hoặc đã `down -v` | Chạy lại lệnh tạo login ở mục 3 |
| sqlfluff `PRS Found unparsable section` | Từ khóa T-SQL làm tên cột (`Class`) | Bọc ngoặc vuông `[Class]` |
| sqlfluff `LT12` / black "would reformat" | File thiếu dòng trống cuối | `python -m sqlfluff fix dbt/models`, `python -m black airflow/dags`; bật VS Code *Files: Insert Final Newline* |
| `sqlfluff.exe` bị chặn (Application Control policy) | Smart App Control | Dùng `.\.venv\Scripts\python -m sqlfluff ...` |
| Freshness ra ERROR | Ngưỡng `error_after` nhỏ hơn tuổi dữ liệu 2014 | Xem mục 6 |
| CI `Login timeout expired` | SQL Server tạm chưa sẵn sàng / mật khẩu yếu | Re-run job; secret `MSSQL_SA_PASSWORD` phải đủ mạnh |
| Deploy không push được tag (403) | Workflow chưa có quyền ghi | Settings → Actions → General → Workflow permissions: *Read and write* |
| Job *Publish dbt docs* lỗi | Chưa bật GitHub Pages | Settings → Pages → Source: *GitHub Actions* |

Lệnh hữu ích: `docker compose logs -f airflow-scheduler`, `docker compose restart airflow-scheduler airflow-webserver`,
`docker compose down` (**không** dùng `down -v` nếu không muốn xóa database).

## 11. Cấu trúc thư mục

```
.github/
  actions/setup-dbt-sqlserver/   # composite action: SQL Server tạm + AdventureWorks + ODBC 18 + dbt
  workflows/                     # ci.yml, deploy.yml, rollback.yml, deployment-report.yml
airflow/dags/dbt_dag.py          # DAG dbt_transform
dbt/
  models/bronze|silver|gold/     # models + schema.yml (mô tả + test)
  macros/generate_schema_name.sql
  tests/                         # 2 singular test + generic/ (4 custom generic test)
  profiles.yml                   # target dev / test / prod / ci đọc biến môi trường
docs/                            # ARCHITECTURE, RUNBOOK, PERFORMANCE, architecture.png, tài liệu môn học
  report/, presentation/         # báo cáo PDF, slide PDF (Git LFS)
  demo/                          # kịch bản video demo
scripts/                         # benchmark_gold.py, dbt_pr_report.py
docker-compose.yml
```

## 12. Thành viên

| Thành viên | MSSV | Phụ trách |
|---|---|---|
| Nguyễn Phúc Thọ | 23127123 | dbt models, testing, Airflow, CI/CD |
| Đỗ Duy Đông | 23127171 |tài liệu |


## 13. Sử dụng AI

Theo quy định của môn học ("Using AI tools for learning and debugging (with disclosure)"), nhóm khai báo:
đã dùng trợ lý AI **Claude (Anthropic)** để tham khảo cách cấu trúc workflow GitHub Actions, gỡ lỗi
(sqlfluff, cấu hình schema của dbt-sqlserver, freshness), gợi ý script benchmark và soạn thảo tài liệu.
Toàn bộ code đã được nhóm đọc hiểu, chạy thử trên môi trường thật (máy local và GitHub Actions) và chỉnh sửa
trước khi đưa vào repo; mọi số liệu trong tài liệu đều lấy từ kết quả chạy thật.
