"""
Benchmark: why the pipeline materializes Silver/Gold as columnstore tables.

Compares the same dashboard questions answered 4 ways:
  1. views       - computed on the fly from the Bronze views (no materialization)
  2. rowstore    - from a plain rowstore (heap) copy of the Silver fact table
  3. columnstore - from the Silver table as dbt builds it (clustered columnstore)
  4. gold        - from the pre-aggregated Gold table (columnstore)

For each query: median elapsed time over N runs (after warm-up) and logical reads
(from SET STATISTICS IO). Also compares storage size rowstore vs columnstore.

Run (PowerShell, from the project root):
    Get-Content scripts\benchmark_gold.py | docker compose exec -T dbt python - dev

The last argument is the dbt schema prefix (dev or prod). The script creates a temporary
schema "bench" and drops it at the end.
"""

import os
import re
import statistics
import sys
import time

import pyodbc

PREFIX = sys.argv[1] if len(sys.argv) > 1 else "dev"
RUNS = 15
WARMUP = 3

BRONZE, SILVER, GOLD = f"{PREFIX}_bronze", f"{PREFIX}_silver", f"{PREFIX}_gold"

CONN_STR = (
    f"DRIVER={{{os.getenv('DBT_DRIVER', 'ODBC Driver 17 for SQL Server')}}};"
    f"SERVER={os.getenv('DBT_SERVER', 'host.docker.internal')},1433;"
    "DATABASE=AdventureWorks2014;"
    f"UID={os.getenv('DBT_USER', 'imrandbtnew')};"
    f"PWD={os.getenv('DBT_PASSWORD', 'Imran@12345')};"
    "TrustServerCertificate=yes;"
)

QUERIES = {
    "Q1 Doanh thu theo thang va kenh": {
        "views": f"""
            select year(order_date) y, month(order_date) m, online_order_flag ch,
                   sum(line_total) revenue, count(distinct sales_order_id) orders
            from {BRONZE}.brnz_sales_orders
            group by year(order_date), month(order_date), online_order_flag""",
        "rowstore": """
            select year(order_date) y, month(order_date) m, order_channel ch,
                   sum(line_total) revenue, count(distinct sales_order_id) orders
            from bench.sales_rowstore
            group by year(order_date), month(order_date), order_channel""",
        "columnstore": f"""
            select year(order_date) y, month(order_date) m, order_channel ch,
                   sum(line_total) revenue, count(distinct sales_order_id) orders
            from {SILVER}.slvr_sales_orders
            group by year(order_date), month(order_date), order_channel""",
        "gold": f"""
            select year(order_date) y, month(order_date) m,
                   sum(total_revenue) revenue, sum(online_orders) online_orders,
                   sum(offline_orders) offline_orders
            from {GOLD}.gld_sales_summary
            group by year(order_date), month(order_date)""",
    },
    "Q2 Top 10 khach hang theo doanh thu": {
        "views": f"""
            select top 10 c.CustomerID, sum(s.line_total) revenue,
                   count(distinct s.sales_order_id) orders
            from {BRONZE}.brnz_sales_orders s
            join {BRONZE}.brnz_customers c on c.CustomerID = s.customer_id
            group by c.CustomerID order by revenue desc""",
        "rowstore": """
            select top 10 customer_id, sum(line_total) revenue,
                   count(distinct sales_order_id) orders
            from bench.sales_rowstore
            group by customer_id order by revenue desc""",
        "columnstore": f"""
            select top 10 customer_id, sum(line_total) revenue,
                   count(distinct sales_order_id) orders
            from {SILVER}.slvr_sales_orders
            group by customer_id order by revenue desc""",
        "gold": f"""
            select top 10 customer_id, total_revenue, total_orders
            from {GOLD}.gld_customer_metrics order by total_revenue desc""",
    },
    "Q3 Top 10 san pham theo loi nhuan": {
        "views": f"""
            select top 10 p.ProductID,
                   sum(s.line_total) - sum(s.order_qty) * max(p.StandardCost) profit
            from {BRONZE}.brnz_sales_orders s
            join {BRONZE}.brnz_products p on p.ProductID = s.product_id
            group by p.ProductID order by profit desc""",
        "rowstore": f"""
            select top 10 s.product_id,
                   sum(s.line_total) - sum(s.order_qty) * max(p.standard_cost) profit
            from bench.sales_rowstore s
            join {SILVER}.slvr_products p on p.product_id = s.product_id
            group by s.product_id order by profit desc""",
        "columnstore": f"""
            select top 10 s.product_id,
                   sum(s.line_total) - sum(s.order_qty) * max(p.standard_cost) profit
            from {SILVER}.slvr_sales_orders s
            join {SILVER}.slvr_products p on p.product_id = s.product_id
            group by s.product_id order by profit desc""",
        "gold": f"""
            select top 10 product_id, total_profit
            from {GOLD}.gld_product_performance order by total_profit desc""",
    },
}

READS = re.compile(r"logical reads (\d+)")


def run_once(cur, sql):
    """Execute a query, fetch all rows, return (elapsed ms, logical reads)."""
    start = time.perf_counter()
    cur.execute(sql)
    reads = 0
    while True:
        if cur.description:
            cur.fetchall()
        for _, msg in cur.messages:
            reads += sum(int(x) for x in READS.findall(msg))
        if not cur.nextset():
            break
    return (time.perf_counter() - start) * 1000, reads


def size_kb(cur, table):
    cur.execute(f"exec sp_spaceused '{table}'")
    row = cur.fetchone()
    return int(str(row[2]).split()[0])  # reserved, e.g. '2504 KB'


def main():
    conn = pyodbc.connect(CONN_STR, autocommit=True)
    cur = conn.cursor()

    cur.execute("if schema_id('bench') is null exec('create schema bench')")
    cur.execute("drop table if exists bench.sales_rowstore")
    cur.execute(f"select * into bench.sales_rowstore from {SILVER}.slvr_sales_orders")
    cur.execute("set statistics io on")

    print(
        f"# Benchmark ({PREFIX}), median of {RUNS} runs after {WARMUP} warm-up runs\n"
    )
    print("| Query | Cach doc | Thoi gian (ms) | Logical reads |")
    print("|---|---|---:|---:|")
    for name, variants in QUERIES.items():
        for variant, sql in variants.items():
            for _ in range(WARMUP):
                run_once(cur, sql)
            results = [run_once(cur, sql) for _ in range(RUNS)]
            ms = statistics.median(r[0] for r in results)
            reads = results[-1][1]
            print(f"| {name} | {variant} | {ms:.1f} | {reads:,} |")

    cur.execute("set statistics io off")
    row_kb = size_kb(cur, "bench.sales_rowstore")
    col_kb = size_kb(cur, f"{SILVER}.slvr_sales_orders")
    cur.execute(f"select count(*) from {SILVER}.slvr_sales_orders")
    rows = cur.fetchone()[0]
    print(f"\n| Luu tru bang fact ({rows:,} dong) | Dung luong (KB) |")
    print("|---|---:|")
    print(f"| rowstore (heap) | {row_kb:,} |")
    print(f"| clustered columnstore | {col_kb:,} |")
    print(f"| Tiet kiem | {1 - col_kb / row_kb:.0%} |")

    cur.execute("drop table if exists bench.sales_rowstore")
    cur.execute("drop schema if exists bench")
    conn.close()


if __name__ == "__main__":
    main()
