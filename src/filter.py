import json
import yaml
import logging
import re
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Set
from configs.paths import ProjectPaths


class DataEngineerFilter:
    """
    gold_jsonl = DataEngineerFilter()
    gold_jsonl.run(target_date = DATE)
    """
    def __init__(self, paths_config: ProjectPaths):
        # 設定路徑
        self.root = paths_config.BASE
        self.silver_base = paths_config.SILVER
        self.gold_base = paths_config.GOLD
        
        # 載入關鍵字配置
        self.config_dir = paths_config.YAML
        self.job_keywords = self._load_keywords("job_description.yaml")
        self.tech_keywords = self._load_keywords("tech_stack.yaml")
        
        # 建立關鍵字集合（大小寫不敏感）
        self.all_keywords = self._build_all_keywords()
        # 設定日誌
        logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
        self.logger = logging.getLogger(__name__)
    
    def _load_keywords(self, filename: str) -> Dict[str, List[str]]:
        """載入 YAML 關鍵字文件"""
        try:
            filepath = self.config_dir / filename
            with open(filepath, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        except Exception as e:
            self.logger.error(f"載入 {filename} 失敗: {e}")
            return {}
    
    def _build_all_keywords(self) -> set:
        return {
            kw.lower().strip()
            for d in (self.job_keywords, self.tech_keywords)
            for v in d.values()
            if isinstance(v, list)
            for kw in v
            if kw and kw.strip()
        }
    
    def _contains_keyword(self, text: str, keyword_set: Set[str]) -> bool:
        """檢查文本是否包含關鍵字集合中的任何關鍵字"""
        if not text or not keyword_set:
            return False
        
        text_lower = text.lower()
        for keyword in keyword_set:
            # 使用正則表達式確保完整單詞匹配
            pattern = r'\b' + re.escape(keyword) + r'\b'
            if re.search(pattern, text_lower):
                return True
        return False
    
    def _is_de(self, job: Dict[str, Any]) -> bool:
        job_title = job.get("job_title", "")
        description = job.get("description", "")
        required_skills = job.get("required_skills", [])

        # 組合文字
        all_skills_text = " ".join(required_skills) if required_skills else ""
        all_text = f"{job_title} {description} {all_skills_text}"

        # 三個面向
        title_match = self._contains_keyword(job_title, self.all_keywords)
        jd_match = self._contains_keyword(description, self.all_keywords)
        tech_match = self._contains_keyword(all_text, self.all_keywords)

        # 至少命中兩個
        matches = sum([title_match, jd_match, tech_match])

        return matches >= 2
    
    
    def get_latest_silver_date_dir(self):
            """獲取最新的 silver 日期目錄"""
            # cloudpathlib 的 GSPath 支援 iterdir()，會自動列出 GCS 上的「資料夾前綴」
            date_dirs = [d for d in self.silver_base.iterdir() if d.is_dir()]
            if not date_dirs:
                raise FileNotFoundError("Silver 資料夾內空空如也，沒資料可以篩選喔！")
            
            # 按日期排序，取最新的
            date_dirs.sort(reverse=True)
            return date_dirs[0]

    def load_silver_jobs(self, date_dir) -> List[Dict[str, Any]]:
            # GSPath 支援 glob()
            jsonl_file = next(date_dir.glob("*.jsonl"), None)

            if not jsonl_file:
                self.logger.warning(f"在 {date_dir} 中沒有找到 JSONL 檔案")
                return []

            all_jobs = []

            try:
                # 🔥 修改點 1：使用 jsonl_file.open() 而非內建 open()
                # 這樣當檔案在 GCS 上時，它會自動處理串流讀取
                with jsonl_file.open('r', encoding='utf-8') as f:
                    for line in f:
                        if line.strip():
                            job = json.loads(line.strip())
                            all_jobs.append(job)

            except Exception as e:
                self.logger.error(f"讀取檔案失敗 {jsonl_file.name}: {e}")

            return all_jobs
        
    def filter_jobs(self, jobs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """篩選資料工程師職缺"""
        filtered_jobs = []

        for job in jobs:
            if self._is_de(job):
                job["is_DE"] = True
                filtered_jobs.append(job)

        return filtered_jobs

    def save_to_gold(self, jobs: List[Dict[str, Any]], date_str: str):
            """保存篩選結果到 gold 層"""
            # 創建 gold 日期目錄
            gold_date_dir = self.gold_base / date_str
            gold_date_dir.mkdir(parents=True, exist_ok=True)
            
            # 輸出檔案路徑
            output_path = gold_date_dir / f"{date_str}_filtered.jsonl"
            
            # 🔥 修改點 2：使用 output_path.open('w')
            # 寫入完成後，cloudpathlib 會自動將暫存檔上傳至 GCS 的 Gold 路徑
            with output_path.open('w', encoding='utf-8') as f:
                for job in jobs:
                    f.write(json.dumps(job, ensure_ascii=False) + '\n')
            
            return output_path

    def run(self, target_date: str = None):
        try:
            if target_date:
                date_dir = self.silver_base / target_date
                # GSPath 的 .exists() 會發送 API 請求確認 GCS 上是否存在該路徑
                if not date_dir.exists():
                    self.logger.error(f"日期目錄不存在: {date_dir}")
                    # 使用 iterdir() 列出可用日期
                    available_dates = [d.name for d in self.silver_base.iterdir() if d.is_dir()]
                    self.logger.info(f"可用的日期: {available_dates}")
                    return
            else:
                date_dir = self.get_latest_silver_date_dir()
            
            date_str = date_dir.name
            self.logger.info(f"開始處理日期: {date_str}")
            
            # 載入 silver 職缺數據 (已改用路徑物件的 open)
            jobs = self.load_silver_jobs(date_dir)
            if not jobs:
                self.logger.warning("沒有載入到任何職缺數據")
                return

            # 篩選職缺
            filtered_jobs = self.filter_jobs(jobs)
            self.logger.info(f"篩選出 {len(filtered_jobs)} 筆職缺，原本有 {len(jobs)} 筆")
            
            if filtered_jobs:
                # 保存至 gold (已改用路徑物件的 open)
                output_path = self.save_to_gold(filtered_jobs, date_str)
                self.logger.info(f"✅ 結果已保存到: {output_path}")
            else:
                self.logger.warning("沒有篩選出任何職缺")
                
        except Exception as e:
            self.logger.error(f"執行過程發生錯誤: {e}")


if __name__ == "__main__":
    # 使用範例
    filter_tool = DataEngineerFilter()
    
    # 處理最新的日期
    filter_tool.run()
    
    # 如果要處理特定日期，可以這樣使用：
    # filter_tool.run(specific_date="2026-04-13")