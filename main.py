import asyncio
from crawler.collector import JobCollector
from crawler.cleaner import CleanedJob, JobCleaner
from crawler.filter import DataEngineerFilter
"""
蒐集過去資料(2026-04-15蒐集，本機命名為2026-01-01)
"""
# collector.py
K = "資料工程師" # 職稱
U = "https://www.104.com.tw/" # 104首頁
DATE = "2026-01-01"
# bronze_json_by_page = JobCollector(keyword = K, search_url = U)
# asyncio.run(bronze_json_by_page.intercept_auth_headers())
# bronze_json_by_page.fetch_all(max_pages = 150, order = 15, target_date = DATE) 

# cleaner.py
# silver_jsonl = JobCleaner()
# silver_jsonl.run(target_date = DATE)

# filter.py
# gold_jsonl = DataEngineerFilter()
# gold_jsonl.run(target_date = DATE)

