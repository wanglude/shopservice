from dataclasses import dataclass, field
import os
from dotenv import load_dotenv
from pathlib import Path
ROOT_DIR = Path(__file__).resolve().parent.parent.parent

load_dotenv()

@dataclass
class Config:

    # 定义项目的目录结构
    pre_trained_dir = ROOT_DIR / "pretrained" # 定义预训练的目录位置
    checkpoint_dir = ROOT_DIR / "checkpoint" # 定义检查点的目录位置
    data_dir = ROOT_DIR / "data" # 定义数据的目录位置
    log_dir = ROOT_DIR / "logs" # 定义日志的目录位置

    # 从环境变量读取
    default_model: str = field(default_factory=lambda: os.getenv("DEFAULT_MODEL", ""))
    model_api_key:str =field(default_factory=lambda: os.getenv("OPENAI_API_KEY", ""))
    model_base_url:str = field(default_factory=lambda: os.getenv("OPENAI_BASE_URL", ""))
    @classmethod # 类方法，不需要实例化就可以调用的方法
    def from_env(cls):
        return cls()

_config = None

def get_config()->Config:
    global _config
    if _config is None:
        _config = Config.from_env()
    return _config

if __name__ == "__main__":
    cfg = get_config()
    print(cfg.default_model)