from dataclasses import dataclass, field
import os
from dotenv import load_dotenv

load_dotenv()

@dataclass
class Config:

    # 从环境变量读取
    default_model: str = field(
        default_factory=lambda: os.getenv("DEFAULT_MODEL", "")
    )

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