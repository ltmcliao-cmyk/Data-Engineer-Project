from pathlib import Path
from cloudpathlib import GSPath

class ProjectPaths:
    def __init__(self, use_gcs: bool = False, bucket_name: str = None):
        
        local_root = Path(__file__).resolve().parent.parent
        
        if use_gcs and bucket_name:
            self.BASE = GSPath(f"gs://{bucket_name}")
        else:
            self.BASE = local_root

        self.RAW    = self.BASE / "data" / "raw"     
        self.SILVER = self.BASE / "data" / "silver" 
        self.GOLD   = self.BASE / "data" / "gold"    
     
        # ⚠️ 重點：設定檔永遠跟著程式碼走（都在本地容器內），所以強制用 local_root
        self.CONFIGS = local_root / "configs"        
        self.YAML    = self.CONFIGS / "104_DE_yaml"
