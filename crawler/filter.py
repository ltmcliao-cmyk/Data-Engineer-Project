import json
import yaml
import re
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Set
import logging


class DataEngineerFilter:
    def __init__(self, data_root: str = "data"):
        # 設定路徑
        self.root = Path(__file__).resolve().parent.parent / data_root
        self.silver_base = self.root / "silver"
        self.gold_base = self.root / "gold"
        
        # 載入關鍵字配置
        self.config_dir = Path(__file__).resolve().parent
        self.job_keywords = self._load_keywords("job_description.yaml")
        self.tech_keywords = self._load_keywords("tech_stack.yaml")
        
        # 建立關鍵字集合（大小寫不敏感）
        self.title_keywords = self._build_keyword_set(self.job_keywords.get("job_titles", []))
        self.responsibility_keywords = self._build_keyword_set(self.job_keywords.get("responsibilities", []))
        self.skill_keywords = self._build_keyword_set(self.job_keywords.get("skills", []))
        self.tool_keywords = self._build_keyword_set(self.job_keywords.get("tools", []))
        
        # 技術關鍵字集合
        self.programming_lang_keywords = self._build_keyword_set(self.tech_keywords.get("programming_languages", []))
        self.distributed_framework_keywords = self._build_keyword_set(self.tech_keywords.get("distributed_frameworks", []))
        self.data_processing_keywords = self._build_keyword_set(self.tech_keywords.get("data_processing", []))
        self.data_storage_keywords = self._build_keyword_set(self.tech_keywords.get("data_storage", []))
        self.cloud_platform_keywords = self._build_keyword_set(self.tech_keywords.get("cloud_platforms", []))
        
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
    
    def _build_keyword_set(self, keywords: List[str]) -> Set[str]:
        """建立大小寫不敏感的關鍵字集合"""
        if not keywords:
            return set()
        return {keyword.lower().strip() for keyword in keywords if keyword.strip()}
    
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
    
    def _calculate_match_score(self, job: Dict[str, Any]) -> int:
        """計算職缺匹配分數"""
        score = 0
        
        # 檢查職稱
        job_title = job.get("job_title", "")
        description = job.get("description", "")
        required_skills = job.get("required_skills", [])
        
        # 職稱匹配（最高權重）
        if self._contains_keyword(job_title, self.title_keywords):
            score += 10
        
        # 職責匹配
        if self._contains_keyword(job_title + " " + description, self.responsibility_keywords):
            score += 5
        
        # 技能匹配
        if self._contains_keyword(job_title + " " + description, self.skill_keywords):
            score += 3
        
        # 工具匹配
        if self._contains_keyword(job_title + " " + description, self.tool_keywords):
            score += 2
        
        # 檢查技術堆棧
        all_skills_text = " ".join(required_skills) if required_skills else ""
        all_text = f"{job_title} {description} {all_skills_text}"
        
        # 程式語言匹配
        if self._contains_keyword(all_text, self.programming_lang_keywords):
            score += 3
        
        # 分散式框架匹配
        if self._contains_keyword(all_text, self.distributed_framework_keywords):
            score += 4
        
        # 數據處理工具匹配
        if self._contains_keyword(all_text, self.data_processing_keywords):
            score += 4
        
        # 數據存儲匹配
        if self._contains_keyword(all_text, self.data_storage_keywords):
            score += 3
        
        # 雲端平台匹配
        if self._contains_keyword(all_text, self.cloud_platform_keywords):
            score += 3
        
        return score
    
    def _is_data_engineer_job(self, job: Dict[str, Any]) -> bool:
        """判斷是否為資料工程師職缺"""
        job_title = job.get("job_title", "")
        description = job.get("description", "")
        
        # 規則 1: 職稱直接包含資料工程師相關關鍵字
        if self._contains_keyword(job_title, self.title_keywords):
            return True
        
        # 規則 2: 職稱 + 描述包含資料工程師職責關鍵字
        title_desc = f"{job_title} {description}"
        if (self._contains_keyword(title_desc, self.responsibility_keywords) or 
            self._contains_keyword(title_desc, self.data_processing_keywords)):
            return True
        
        # 規則 3: 包含重要的資料工程師技術關鍵字組合
        all_skills_text = " ".join(job.get("required_skills", []))
        all_text = f"{job_title} {description} {all_skills_text}"
        
        # 檢查是否有資料工程師典型的技術組合
        has_sql = self._contains_keyword(all_text, {"sql"})
        has_python = self._contains_keyword(all_text, {"python"})
        has_etl = self._contains_keyword(all_text, {"etl", "elt", "data pipeline"})
        has_data_storage = self._contains_keyword(all_text, self.data_storage_keywords)
        
        # 如果有 SQL + (Python 或 ETL 或 數據存儲)，則認為是資料工程師職缺
        if has_sql and (has_python or has_etl or has_data_storage):
            return True
        
        return False
    
    def get_latest_silver_date_dir(self) -> Path:
        """獲取最新的 silver 日期目錄"""
        date_dirs = [d for d in self.silver_base.iterdir() if d.is_dir()]
        if not date_dirs:
            raise FileNotFoundError("Silver 資料夾內空空如也，沒資料可以篩選喔！")
        
        # 按日期排序，取最新的
        date_dirs.sort(reverse=True)
        return date_dirs[0]
    
    def load_silver_jobs(self, date_dir: Path) -> List[Dict[str, Any]]:
        """載入指定日期的 silver 職缺數據"""
        jsonl_files = list(date_dir.glob("*.jsonl"))
        if not jsonl_files:
            self.logger.warning(f"在 {date_dir} 中沒有找到 JSONL 檔案")
            return []
        
        all_jobs = []
        for jsonl_file in jsonl_files:
            try:
                with open(jsonl_file, 'r', encoding='utf-8') as f:
                    for line in f:
                        job = json.loads(line.strip())
                        all_jobs.append(job)
                self.logger.info(f"已載入 {len(all_jobs)} 筆職缺從 {jsonl_file.name}")
            except Exception as e:
                self.logger.error(f"讀取檔案失敗 {jsonl_file.name}: {e}")
        
        return all_jobs
    
    def filter_jobs(self, jobs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """篩選資料工程師職缺"""
        filtered_jobs = []
        
        for job in jobs:
            if self._is_data_engineer_job(job):
                # 計算匹配分數並添加到職缺中
                match_score = self._calculate_match_score(job)
                job["match_score"] = match_score
                filtered_jobs.append(job)
        
        # 按匹配分數排序
        filtered_jobs.sort(key=lambda x: x.get("match_score", 0), reverse=True)
        return filtered_jobs
    
    def save_to_gold(self, jobs: List[Dict[str, Any]], date_str: str):
        """保存篩選結果到 gold 層"""
        # 創建 gold 日期目錄
        gold_date_dir = self.gold_base / date_str
        gold_date_dir.mkdir(parents=True, exist_ok=True)
        
        # 輸出檔案路徑
        output_path = gold_date_dir / f"{date_str}_filtered.jsonl"
        
        # 寫入 JSONL 檔案
        with open(output_path, 'w', encoding='utf-8') as f:
            for job in jobs:
                f.write(json.dumps(job, ensure_ascii=False) + '\n')
        
        self.logger.info(f"已保存 {len(jobs)} 筆篩選後職缺到 {output_path}")
        return output_path
    
    def run(self, specific_date: str = None):
        """主要執行函數"""
        try:
            # 確定目標日期目錄
            if specific_date:
                date_dir = self.silver_base / specific_date
                if not date_dir.exists():
                    self.logger.error(f"日期目錄不存在: {date_dir}")
                    available_dates = [d.name for d in self.silver_base.iterdir() if d.is_dir()]
                    self.logger.info(f"可用的日期: {available_dates}")
                    return
            else:
                date_dir = self.get_latest_silver_date_dir()
            
            date_str = date_dir.name
            self.logger.info(f"開始處理日期: {date_str}")
            
            # 載入 silver 職缺數據
            jobs = self.load_silver_jobs(date_dir)
            if not jobs:
                self.logger.warning("沒有載入到任何職缺數據")
                return
            
            self.logger.info(f"總共載入 {len(jobs)} 筆職缺")
            
            # 篩選資料工程師職缺
            filtered_jobs = self.filter_jobs(jobs)
            self.logger.info(f"篩選出 {len(filtered_jobs)} 筆資料工程師相關職缺")
            
            if filtered_jobs:
                # 顯示匹配分數分佈
                scores = [job.get("match_score", 0) for job in filtered_jobs]
                self.logger.info(f"匹配分數分佈: 最高 {max(scores)}, 最低 {min(scores)}, 平均 {sum(scores)/len(scores):.1f}")
                
                # 顯示前幾個匹配度最高的職缺
                self.logger.info("匹配度最高的前 5 個職缺:")
                for i, job in enumerate(filtered_jobs[:5]):
                    self.logger.info(f"  {i+1}. {job.get('job_title')} (分數: {job.get('match_score')})")
                
                # 保存到 gold 層
                output_path = self.save_to_gold(filtered_jobs, date_str)
                self.logger.info(f"✅ 篩選完成！結果已保存到: {output_path}")
            else:
                self.logger.warning("沒有篩選出任何資料工程師職缺")
                
        except Exception as e:
            self.logger.error(f"執行過程發生錯誤: {e}")


if __name__ == "__main__":
    # 使用範例
    filter_tool = DataEngineerFilter()
    
    # 處理最新的日期
    filter_tool.run()
    
    # 如果要處理特定日期，可以這樣使用：
    # filter_tool.run(specific_date="2026-04-13")