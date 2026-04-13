import json
import re
import logging
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field, ValidationError

# -----------------------------
# 1️⃣ Schema (針對 BigQuery 優化)
# -----------------------------
class CleanedJob(BaseModel):
    job_id: str
    job_title: str
    company_name: str
    location: str
    salary_low: Optional[int] = None
    salary_high: Optional[int] = None
    # 將 20260413 轉為 2026-04-13 以符合 BQ 的 DATE 型別
    appear_date: str 
    job_url: str
    description: str
    required_skills: List[str] = []
    related_majors: List[str] = []
    # 增加爬取時間戳記
    scraped_at: str = Field(default_factory=lambda: datetime.now().strftime("%Y-%m-%dT%H:%M:%S"))

# -----------------------------
# 2️⃣ Cleaner
# -----------------------------
class JobCleaner:
    def __init__(self, data_root: str = "data"):
        # 這裡用 resolve().parent.parent 是為了確保從 crawler/ 執行也能跳回根目錄
        self.root = Path(__file__).resolve().parent.parent / data_root
        self.raw_base = self.root / "raw"
        self.silver_base = self.root / "silver"

        logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
        self.logger = logging.getLogger(__name__)

    def _get_latest_date_dir(self) -> Path:
        # 加上排序，確保拿到的真的是日期最大（最新）的那一個
        date_dirs = [d for d in self.raw_base.iterdir() if d.is_dir()]
        if not date_dirs:
            raise FileNotFoundError("Raw 資料夾內空空如也，沒東西可以洗喔！")
        return max(date_dirs, key=lambda x: x.name)

    def format_date(self, date_str: str) -> str:
        """將 20260413 轉為 2026-04-13"""
        if len(date_str) == 8:
            return f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:]}"
        return date_str

    def parse_salary(self, val: Any) -> Optional[int]:
        try:
            val = int(val)
            return val if val > 0 else None
        except:
            return None

    def clean_text(self, text: str) -> str:
        if not text: return ""
        # 移除 [[[xxx]]] 並清理多餘空白
        text = re.sub(r"\[\[\[(.*?)\]\]\]", r"\1", text)
        text = re.sub(r"\s+", " ", text)
        return text.strip()

    def extract_jobs(self, raw_data: Any) -> List[Dict]:
        """從原始數據提取職缺列表"""
        if isinstance(raw_data, dict):
            # 104 API 標準結構: data 直接包含職缺數組
            data_content = raw_data.get("data")
            if isinstance(data_content, list):
                return data_content
            # 備用結構: data -> list
            if isinstance(data_content, dict):
                job_list = data_content.get("list")
                if isinstance(job_list, list):
                    return job_list
            # 萬一 scraper 存檔時已經是 list 部分
            if "list" in raw_data and isinstance(raw_data["list"], list):
                return raw_data["list"]
        elif isinstance(raw_data, list):
            return raw_data
        return []

    def clean_item(self, raw_job: Dict[str, Any]) -> Optional[CleanedJob]:
        try:
            # 處理技能列表
            raw_skills = raw_job.get("pcSkills", [])
            skills = []
            if isinstance(raw_skills, list):
                skills = [s.get("description") for s in raw_skills if isinstance(s, dict) and s.get("description")]

            # 處理科系列表
            raw_majors = raw_job.get("major", [])
            majors = raw_majors if isinstance(raw_majors, list) else []

            cleaned_data = {
                "job_id": str(raw_job.get("jobNo", "")),
                "job_title": self.clean_text(raw_job.get("jobName", "")),
                "company_name": self.clean_text(raw_job.get("custName", "")),
                "location": raw_job.get("jobAddrNoDesc", ""),
                "salary_low": self.parse_salary(raw_job.get("salaryLow")),
                "salary_high": self.parse_salary(raw_job.get("salaryHigh")),
                # 轉換日期格式
                "appear_date": self.format_date(raw_job.get("appearDate", "")),
                "job_url": raw_job.get("link", {}).get("job", "") if isinstance(raw_job.get("link"), dict) else "",
                "description": self.clean_text(raw_job.get("description", "")),
                "required_skills": skills,
                "related_majors": majors
            }

            return CleanedJob(**cleaned_data)

        except Exception as e:
            self.logger.warning(f"⚠️ 跳過職缺 {raw_job.get('jobNo')}: {e}")
            return None

    def run(self, specific_date: str = None):
        target_dir = self.raw_base / specific_date if specific_date else self._get_latest_date_dir()
        date_str = target_dir.name

        # 輸出到 2_silver/日期/日期.jsonl
        output_dir = self.silver_base / date_str
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = output_dir / f"{date_str}_cleaned.jsonl"

        seen_ids = set()
        count = 0

        # 用 'w' 模式開啟，確保每次跑都是產出全新的當日乾淨資料
        with open(output_path, "w", encoding="utf-8") as f_out:
            for json_file in target_dir.glob("*.json"):
                try:
                    with open(json_file, "r", encoding="utf-8") as f_in:
                        raw_data = json.load(f_in)
                except Exception as e:
                    self.logger.error(f"❌ 讀取檔案失敗 {json_file.name}: {e}")
                    continue

                jobs = self.extract_jobs(raw_data)

                for job in jobs:
                    jid = job.get("jobNo")
                    if not jid or jid in seen_ids:
                        continue

                    cleaned = self.clean_item(job)
                    if cleaned:
                        # model_dump() 是 Pydantic v2 的寫法，非常標準
                        f_out.write(json.dumps(cleaned.model_dump(), ensure_ascii=False) + "\n")
                        seen_ids.add(jid)
                        count += 1

        self.logger.info(f"✨ 清洗完畢！共處理 {count} 筆唯一職缺 → {output_path}")

if __name__ == "__main__":
    cleaner = JobCleaner()
    cleaner.run()