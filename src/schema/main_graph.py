import sys
from pathlib import Path
PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT/"external_lib"/"uie_pytorch"))

from langgraph.graph.state import CompiledStateGraph
from langgraph.graph import StateGraph, END
from src.schema.base import setup_logging
from src.schema.state import GraphState, create_default_state
from src.nodes.entry_node import EntryNode
from src.nodes.spell_check_node import SpellCheckNode
from src.nodes.entity_extraction_node import EntityExtractionNode
from dotenv import load_dotenv

load_dotenv()


def create_query_graph() -> CompiledStateGraph:
    """
        创建流程图
        Returns:
            编译后的 CompiledStateGraph 实例
    """
    # 1. 定义图状态的工作流
    workflow = StateGraph(GraphState)

    # 2. 实例化各个节点
    nodes = {
        "entry_node": EntryNode(),
        "spell_check_node": SpellCheckNode(),
        "entity_extraction_node": EntityExtractionNode(),

    }

    # 3. 添加节点到图状态的工作流中
    for name, node in nodes.items():
        workflow.add_node(name, node)

    # 4. 设置图状态工作流的入口节点
    workflow.set_entry_point("entry_node")

    # 5. 添加顺序边
    workflow.add_edge("entry_node","spell_check_node")
    workflow.add_edge("spell_check_node", "entity_extraction_node")
    workflow.add_edge("entity_extraction_node", END)

    # 6. 返回构建好的图工作流
    return workflow.compile()

_app = create_query_graph()

def run_query(session_id, question:str):
    # 1。 创建工作流的初始状态
    initial_state = create_default_state(session_id=session_id, question=question)

    # 2。执行工作流
    final_state = None
    for event in _app.stream(initial_state):
        for key, value in event.items():
            print(f"节点：{key}")
            # print(f"状态：{value}")
            final_state = value
    # 3。返回最后一个节点执行后的状态
    return final_state or initial_state


if __name__ == "__main__":
    setup_logging()
    #万豪万家浙江冬日两家浙江老牌房企。 万好万家浙江东日两家浙江老牌房企。
    # question = "万豪万家浙江冬日两家浙江老牌房企。"
    # question = "我好喜换你"
    # question = "如今，Anthropic的大模型越来越葱明了。但这家公司作出了一个破具争议的决定，12月18日宣布，从下一代Claude Opus模型开始，将限制外部用户利用它开展大模型预训练研九，但它内部研究模型不受这一线制。Anthropic给出的理由是“安全”，认为内部研发的风险可以管控，外部研究则难以掌握。"
    question = "你们店铺小米12S Ultra有红色的吗？"
    result = run_query("test", question)
    print(result)

    # 显示整个图
    _app.get_graph().print_ascii() # 在控制台中显示图结构