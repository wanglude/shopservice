"""
定义拼写纠错的节点，对用户输入的问题使用Agent进行纠错
"""
from src.schema.base import BaseNode
from src.schema.state import GraphState
from src.schema.exceptions import  ValidationError

class SpellCheckNode(BaseNode):
    name = "spell_check_node"

    def process(self, state:GraphState)->GraphState:
        """
        拼写纠错
        :param state:
        :return:
        """
        self.log_step(self.name, "拼写纠错执行自己的业务逻辑了。。。。")

        question = state.get("question") or ""
        if not question:
            raise ValidationError("用户问题为空！", self.name)

        return state