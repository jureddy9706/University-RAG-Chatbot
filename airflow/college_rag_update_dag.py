# dags/college_rag_update_dag.py

import os
import sys
from airflow.decorators import dag, task
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))


default_args = {
    "owner": "airflow",
    "depends_on_past": False,
    "email_on_failure": False,
    "email_on_retry": False,
    "retries": 1,
    "retry_delay": timedelta(minutes=2),
}

@dag(
    dag_id="college_rag_update_dag",
    description="Scrape and embed with config params",
    default_args=default_args,
    start_date=datetime(2025, 1, 1, tzinfo=timezone.utc),
    schedule_interval="0 2 1 * *",
    catchup=False,
    tags=["college", "rag", "chromadb"],
)
def college_rag_update_flow():

    @task()
    def scrape_task():
        from app.scrape_website import scrape_main
        scrape_main()

    @task()
    def embed_task():
        from app.embed_documents import embed_main
        embed_main()

    scrape = scrape_task()
    embed = embed_task()

    scrape >> embed

dag = college_rag_update_flow()
