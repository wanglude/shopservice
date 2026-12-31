import sys
from pathlib import Path
PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


from langgraph.graph.state import CompiledStateGraph
from langgraph.graph import StateGraph, END
from src.schema.base import setup_logging
from src.schema.state import GraphState, create_default_state
from src.nodes.entry_node import EntryNode
from src.nodes.spell_check_node import SpellCheckNode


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
        "spell_check_node":SpellCheckNode()
    }

    # 3. 添加节点到图状态的工作流中
    for name, node in nodes.items():
        workflow.add_node(name, node)

    # 4. 设置图状态工作流的入口节点
    workflow.set_entry_point("entry_node")

    # 5. 添加顺序边
    workflow.add_edge("entry_node","spell_check_node")
    workflow.add_edge("spell_check_node", END)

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
            print(f"状态：{value}")
            final_state = value
    # 3。返回最后一个节点执行后的状态
    return final_state or initial_state


if __name__ == "__main__":
    setup_logging()
    #万豪万家浙江冬日两家浙江老牌房企。 万好万家浙江东日两家浙江老牌房企。
    question = "万豪万家浙江冬日两家浙江老牌房企。"
    result = run_query("test", "你好")
    print(result)

    # 显示整个图
    _app.get_graph().print_ascii() # 在控制台中显示图结构