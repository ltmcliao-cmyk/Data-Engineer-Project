from pathlib import Path

class ProjectPaths:
    def __init__(self):
        self.BASE = Path(__file__).resolve().parent.parent
        
        self.RAW    = self.BASE / "data" / "raw"     
        self.SILVER = self.BASE / "data" / "silver" 
        self.GOLD   = self.BASE / "data" / "gold"    
     
        self.CONFIGS = self.BASE / "configs"        
        self.YAML    = self.CONFIGS / "crawler"     
