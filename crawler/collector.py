import asyncio
import os
import requests
import json
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict
from playwright.async_api import async_playwright


class JobCollector:
    """
    K = "資料工程師" # 職稱
    U = "https://www.104.com.tw/" # 104首頁
    bronze_json_by_page = JobCollector(keyword = K, search_url = U)
    asyncio.run(bronze_json_by_page.intercept_auth_headers())
    bronze_json_by_page.fetch_all(max_pages = 150, order = 15, target_date = "2026-01-01") 
    
    # data/"raw"/"target_date"/f"{target_date}-{K}-page{page}.json"
    
    """
    def __init__(self, keyword: str, search_url: str):
        self.keyword = keyword
        self.search_url = search_url
        self.api_url = "https://www.104.com.tw/jobs/search/api/jobs"
        self.headers: Optional[Dict[str, str]] = None
        self.data_dir = "data"
        os.makedirs(self.data_dir, exist_ok=True)
        self.cookies: Optional[Dict[str, str]] = None

    # -----------------------------
    # 1️⃣ 拿 headers + cookies 
    # -----------------------------
    async def intercept_auth_headers(self) -> bool:
        print("開始攔截 API...")

        async with async_playwright() as p:
            #開瀏覽器>全新的>開新分頁
            browser = await p.chromium.launch(headless=True) 
            context = await browser.new_context() 
            page = await context.new_page()
            captured = {"headers": None, "cookies": None}
            def handle_response(response):
                if "/jobs/search/api/jobs" in response.url:
                    try:
                        captured["headers"] = response.request.headers
                        print("✅ 抓到 API response")
                        print(f"這是response.url:{response.url}")
                    except:
                        pass

            page.on("response", handle_response)
            try:
                await page.goto(self.search_url, wait_until="domcontentloaded")

                # 🔥 trigger lazy load（關鍵）
                for _ in range(8):
                    await page.mouse.wheel(0, 2500)
                    await page.wait_for_timeout(500)

                    if captured["headers"]:
                        break

                if not captured["headers"]:
                    print("❌ 沒觸發 API")
                    return False

                # cookies（更完整）
                cookies = await context.cookies()
                self.cookies = {c["name"]: c["value"] for c in cookies}

                self.headers = dict(captured["headers"])

                print("✅ headers + cookies 完成")
                return True

            except Exception as e:
                print("❌ error:", e)
                return False

            finally:
                await browser.close()

    # -----------------------------
    # 2️⃣ 打 API（翻頁）
    # -----------------------------
    def fetch_page(self, page: int, order:int):
        if not self.headers:
            raise Exception("還沒拿 headers")

        params = {
            "jobsource": "index_s",
            "keyword": self.keyword,
            "mode": "s",
            "order": order,
            "page": page,
            "pagesize": 20,
            "searchJobs": 1
        }

        res = requests.get(
            self.api_url,
            headers=self.headers,
            cookies=self.cookies,
            params=params
        )

        if res.status_code != 200:
            print(f"❌ page {page} failed:", res.status_code)
            return None

        return res.json()

    # -----------------------------
    # 3️⃣ 自動翻頁
    # -----------------------------


    def fetch_all(self, max_pages: int = 10, order: int = 16, target_date: str = None):
      
        root_dir = Path(__file__).resolve().parent.parent
        
        if target_date:
            today_str = target_date
        else:
            today_str = datetime.now().strftime("%Y-%m-%d")
            
        raw_dir = root_dir / "data" / "raw" / today_str
        raw_dir.mkdir(parents=True, exist_ok=True)

        for page in range(1, max_pages + 1):
            print(f"🚀 正在擷取第 {page} 頁...")

            data = self.fetch_page(page, order)
            if not data:
                print(f" 第 {page} 頁回傳空值，停止抓取。")
                break

            filename = f"{today_str}-{self.keyword}-page{page}.json"
            filepath = raw_dir / filename
            
            # 5. 寫入 JSON (ensure_ascii=False 才能正常顯示中文)
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
                
            print(f"✅ 已儲存至硬碟: {filepath.name}")

if __name__ == "__main__":
    K = "資料工程師"
    U = "https://www.104.com.tw/"
    test = JobCollector(keyword=K,search_url=U)
    test.fetch_all()
