import asyncio
import os
from src.collector import JobCollector
from src.cleaner import CleanedJob, JobCleaner
from src.filter import DataEngineerFilter
from configs.paths import ProjectPaths
"""
蒐集過去資料(2026-04-15蒐集，本機命名為2026-01-01)
"""
# K = "資料工程師" # 職稱
# U = "https://www.104.com.tw/" # 104首頁
# DATE = "2026-01-01"
# paths = ProjectPaths()

# # collector.py
# bronze_json_by_page = JobCollector(keyword = K, search_url = U)
# asyncio.run(bronze_json_by_page.intercept_auth_headers())
# bronze_json_by_page.fetch_all(max_pages = 150, order = 15, target_date = DATE) 

# # cleaner.py
# silver_jsonl = JobCleaner()
# silver_jsonl.run(target_date = DATE)

# # filter.py
# gold_jsonl = DataEngineerFilter()
# gold_jsonl.run(target_date = DATE)

"""
stream data
"""
K = "資料工程師" 
U = "https://www.104.com.tw/" 

USE_GCS = os.getenv("USE_GCS", "false").lower() in {"1", "true", "yes"}
GCS_BUCKET_NAME = os.getenv("GCS_BUCKET_NAME")

if USE_GCS and not GCS_BUCKET_NAME:
    raise ValueError("USE_GCS=true requires GCS_BUCKET_NAME. See .env.example.")

paths = ProjectPaths(use_gcs=USE_GCS, bucket_name=GCS_BUCKET_NAME)

# collector.py
bronze_json_by_page = JobCollector(keyword= K, search_url= U, paths_config= paths)
asyncio.run(bronze_json_by_page.intercept_auth_headers())
bronze_json_by_page.fetch_all(max_pages = 10, order = 16) 

# cleaner.py
silver_jsonl = JobCleaner(paths_config= paths)
silver_jsonl.run()

# filter.py
gold_jsonl = DataEngineerFilter(paths_config= paths)
gold_jsonl.run()
