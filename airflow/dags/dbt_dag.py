"""
DAG dbt_transform: điều phối pipeline dbt Bronze -> Silver -> Gold trên AdventureWorks2014.

Luồng chạy:
    dbt_deps -> source_freshness -> bronze (run, test) -> silver (run, test)
    -> gold (run, test) -> dbt_docs_generate

Mỗi task chạy lệnh dbt bên trong container `dbt` bằng `docker exec`.
Khi một task lỗi, hàm notify_failure ghi log lỗi và (nếu có cấu hình) gửi Slack.
"""

import logging
from datetime import datetime, timedelta

import requests
from airflow import DAG
from airflow.models import Variable
from airflow.operators.bash import BashOperator
from airflow.utils.task_group import TaskGroup

# Tên container dbt do docker compose đặt: <tên project>-dbt-1
DBT_CONTAINER = "dbt_airflow_project-dbt-1"
DBT = f"docker exec {DBT_CONTAINER} dbt"
LAYERS = ["bronze", "silver", "gold"]
# buildable: chỉ chạy test mà mọi model nó phụ thuộc đã được build
TEST_FLAGS = "--indirect-selection buildable"


def notify_failure(context):
    """Gửi cảnh báo khi một task thất bại (log + Slack nếu có webhook)."""
    ti = context["task_instance"]
    message = (
        ":red_circle: Airflow task FAILED\n"
        f"DAG: {ti.dag_id}\n"
        f"Task: {ti.task_id}\n"
        f"Run: {context['run_id']}\n"
        f"Try: {ti.try_number}\n"
        f"Log: {ti.log_url}"
    )
    logging.error(message)

    webhook = Variable.get("slack_webhook_url", default_var=None)
    if not webhook:
        logging.warning("Chưa cấu hình Variable 'slack_webhook_url', bỏ qua Slack.")
        return
    try:
        requests.post(webhook, json={"text": message}, timeout=10)
    except requests.RequestException as exc:
        logging.error("Gửi Slack thất bại: %s", exc)


default_args = {
    "owner": "dataops-team",
    "depends_on_past": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=2),
    "retry_exponential_backoff": True,
    "execution_timeout": timedelta(minutes=30),
    "on_failure_callback": notify_failure,
}

with DAG(
    dag_id="dbt_transform",
    description="Pipeline dbt Bronze -> Silver -> Gold cho AdventureWorks2014",
    default_args=default_args,
    schedule="@daily",
    start_date=datetime(2024, 1, 1),
    catchup=False,
    max_active_runs=1,
    dagrun_timeout=timedelta(hours=2),
    tags=["dbt", "sqlserver", "dataops"],
    doc_md=__doc__,
) as dag:
    dbt_deps = BashOperator(
        task_id="dbt_deps",
        bash_command=f"{DBT} deps",
    )

    source_freshness = BashOperator(
        task_id="source_freshness",
        bash_command=f"{DBT} source freshness",
        doc_md="Kiểm tra độ mới của dữ liệu nguồn. Chỉ lỗi khi vượt ngưỡng error_after.",
    )

    previous = source_freshness
    for layer in LAYERS:
        with TaskGroup(group_id=layer) as group:
            run = BashOperator(
                task_id="run",
                bash_command=f"{DBT} run --select path:models/{layer}",
            )
            # tránh chạy test đối soát gold khi bảng gold chưa tồn tại
            test = BashOperator(
                task_id="test",
                bash_command=f"{DBT} test --select path:models/{layer} {TEST_FLAGS}",
            )
            run >> test
        previous >> group
        previous = group

    docs_generate = BashOperator(
        task_id="dbt_docs_generate",
        bash_command=f"{DBT} docs generate",
    )

    dbt_deps >> source_freshness
    previous >> docs_generate
