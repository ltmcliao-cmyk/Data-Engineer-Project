import json
import re
import logging
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from configs.paths import ProjectPaths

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
    """
    silver_jsonl = JobCleaner()
    silver_jsonl.run(target_date = DATE)
    """
    def __init__(self, paths_config: ProjectPaths):
        
        self.root = paths_config.BASE
        self.raw_base = paths_config.RAW
        self.silver_base = paths_config.SILVER

        logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
        self.logger = logging.getLogger(__name__)

    def _get_latest_date_dir(self) -> Path:
        date_dirs = [d for d in self.raw_base.iterdir() if d.is_dir()]
        if not date_dirs:
            raise FileNotFoundError("Raw 資料夾內空空如也，沒東西可以洗喔！")
        return max(date_dirs, key=lambda x: x.name)

    def format_date(self, date_str: str) -> str:
        
        if len(date_str) == 8:
            return f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:]}"
        return date_str

    def parse_salary(self, val: Any) -> Optional[int]:
            try:
                if val is None:
                    return None
                val = int(val)
                if val <= 10000:
                    return None
                if val <= 0:
                    return None
                if val == 9999999: 
                    return None
                if val >= 300000:           
                    val = val // 12
                return val
            except:
                return None

    def clean_text(self, text: str) -> str:
        if not text: return ""
        # 移除 [[[xxx]]] 並清理多餘空白
        text = re.sub(r"\[\[\[(.*?)\]\]\]", r"\1", text)
        text = re.sub(r"\s+", " ", text)
        return text.strip()

    def extract_jobs(self, raw_data: Any) -> List[Dict]:
        if isinstance(raw_data,dict):
            data_content = raw_data.get("data")
        else:
            data_content = []
        
        return data_content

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

    def run(self, target_date: str = None):
            target_dir = self.raw_base / target_date if target_date else self._get_latest_date_dir()
            date_str = target_dir.name

            # 輸出到 2_silver/日期/日期.jsonl
            output_dir = self.silver_base / date_str
            # ⚠️ cloudpathlib 的 mkdir 在 GCS 上是安全操作（雖然 GCS 沒有真正的資料夾）
            output_dir.mkdir(parents=True, exist_ok=True)
            output_path = output_dir / f"{date_str}_cleaned.jsonl"

            seen_ids = set()
            count = 0

            # 🔥 修改點 1：使用 output_path.open 而不是 open(output_path)
            with output_path.open("w", encoding="utf-8") as f_out:
                # 💡 cloudpathlib 支援 .glob()，這點非常方便
                for json_file in target_dir.glob("*.json"):
                    try:
                        # 🔥 修改點 2：使用 json_file.open 而不是 open(json_file)
                        with json_file.open("r", encoding="utf-8") as f_in:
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
                            # 這裡的寫入邏輯不變
                            f_out.write(json.dumps(cleaned.model_dump(), ensure_ascii=False) + "\n")
                            seen_ids.add(jid)
                            count += 1

            self.logger.info(f"✨ 清洗完畢！共處理 {count} 筆唯一職缺 → {output_path}")

if __name__ == "__main__":
    cleaner = JobCleaner()
    cleaner.run()