"""
实体抽取节点：根据用户的问题抽取实体
"""
from src.schema.base import BaseNode
from src.schema.state import GraphState
from src.schema.exceptions import  ValidationError
from external_lib.uie_pytorch.uie_predictor import  UIEPredictor

class EntityExtractionNode(BaseNode):
    name = "entity_extraction_node"

    def __init__(self):
        super().__init__()

        self.uie_predictor = UIEPredictor(
            model="uie-base",
            schema=[],
            task_path=self.config.checkpoint_dir / "uie" / "model_best"
        )

    def _extract_entity(self, question: str, schema):
        self.uie_predictor.set_schema(schema) # 设置实体抽取的schema
        result = self.uie_predictor(question)[0]
        """
        [
            {
                '商品': [
                            {
                                'end': 11,
                                'probability': np.float32(0.9996733),
                                'start': 0,
                                'text': '小米12S Ultra'
                            },
                            {
                                'end': 11,
                                'probability': np.float32(0.9996733),
                                'start': 0,
                                'text': '小米12S Ultra'
                            }
                        ],
                  '颜色': [
                            {
                                'end': 62,
                                'probability': np.float32(0.999913),
                                'start': 59,
                                'text': '冷杉绿'
                            }
                ]
            }
        ]
        
        ==>{
        '商品':['小米12S Ultra', '小米12S Ultra'],
        '颜色':['冷杉绿']
        }
        """
        for key in result.keys():
            result[key] = [item['text'] for item in result[key]]
        return result

    def process(self, state:GraphState)->GraphState:
        """
        实体抽取
        :param state:
        :return:
        """
        self.log_step(self.name, "开始执行实体抽取")

        # 获取拼写纠错节点后的内容
        question = state.get("corrected_text") or state.get("question")
        if not question:
            raise ValidationError("用户问题为空！", self.name)

        # 意图识别：确定用户想知道什么？-》确定好用户的意图后才能确定schema
        # 进行实体抽取 你们小米12S Ultra有红色的吗？
        schema = ["商品","颜色"] # 需要从用户的需求中抽取具体的关键词
        result = self._extract_entity(question, schema)
        state["entity"] = result
        self.log_step(self.name, f"实体抽取结果：{result}")
        return state