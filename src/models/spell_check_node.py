"""
定义拼写纠错的节点，对用户输入的问题使用Agent进行纠错
"""
from src.schema.base import BaseNode
from src.schema.state import GraphState
from src.schema.exceptions import  ValidationError

class EntryNode(BaseNode):
    name = "entry_node"

    def process(self, state:GraphState)->GraphState:
        """
        处理入口节点：需要处理的个性问题
        :param state:
        :return:
        """
        self.log_step(self.name, "入口节点执行自己的业务逻辑了。。。。")

        question = state.get("question") or ""
        if not question:
            raise ValidationError("用户问题为空！", self.name)

        return state