from pathlib import Path

class ProjectPaths:
    def __init__(self):
        """
        初始化方法，用于设置项目的基础路径和数据、配置层的目录结构。
        使用Path对象处理路径，确保路径在不同操作系统上的兼容性。
        """
        # 获取当前文件所在目录的绝对路径，然后向上两级得到项目根目录
        self.BASE = Path(__file__).resolve().parent.parent
        
        # 資料層 - 定义不同数据处理阶段的目录
        self.RAW    = self.BASE / "data" / "raw"     # 原始数据目录
        self.SILVER = self.BASE / "data" / "silver"  # 清洗后数据目录
        self.GOLD   = self.BASE / "data" / "gold"    # 处理后数据目录
        
        # 配置層 - 定义配置文件和模式定义的目录
        self.CONFIGS = self.BASE / "configs"         # 配置文件根目录
        self.YAML    = self.CONFIGS / "crawler"     # 爬虫配置文件目录
        # self.SCHEMAS = self.CONFIGS / "bq_schemas"  # BigQuery模式定义目录（已注释）

    def __repr__(self):
        return f"<ProjectPaths anchored at {self.BASE}>"

# 實例化，讓別人 import
paths = ProjectPaths()
