import sys
from pathlib import Path
PROJECT_ROOT= Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT /"external_lib"/"uie_pytorch"))
from uie_predictor import UIEPredictor # type:ignore
from pprint import pprint
from src.schema.config import get_config

# 1、默认下载模型
# schema = ['时间', '选手', '赛事名称', '国家', '得分'] # Define the schema for entity extraction
# ie = UIEPredictor(model='uie-base', schema=schema)
# pprint(ie("2月8日上午北京冬奥会自由式滑雪女子大跳台决赛中中国选手谷爱凌以188.25分获得金牌！"))

# 2、指定模型位置进行实体抽取
schema = ["商品", "颜色","版本", "分辨率"]
ie = UIEPredictor(
    model='uie-base',
    schema=schema,
    task_path=get_config().pre_trained_dir/"uie_base_pytorch" #设置模型位置
)
pprint(ie( "小米12S Ultra 骁龙8+旗舰处理器 徕卡光学镜头 2K超视感屏 120Hz高刷 67W快充8GB+128GB 冷杉绿 5G手机"))
"""
[{'颜色': [{'end': 62,
          'probability': np.float32(0.5169821),
          'start': 59,
          'text': '冷杉绿'}]}]
"""