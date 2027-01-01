"""
定义拼写纠错的节点，对用户输入的问题使用Agent进行纠错
"""
from langchain.agents.middleware import ToolRetryMiddleware, ToolCallLimitMiddleware, ModelCallLimitMiddleware

from src.schema.base import BaseNode
from src.schema.state import GraphState
from src.schema.exceptions import  ValidationError

from src.utils.llm_util import get_llm_client
from src.models.spell_models import CorrectionResult, ErrorDetail

from langchain.agents import create_agent
from langchain.tools import tool
from rouge_score import rouge_scorer
import re

system_prompt = """你是一个专业的中文文本纠错专家，擅长识别和修正各种类型的中文错误。
    【可用工具】
     1. query_dictionary(word):查询中文词典，验证疑似错误词汇是否为真实存在的词语。
     2. check_common_errors(text):检查文本中常见的中文输入错误（比如拼音相似错误、形近词错误等）
     
    【错误类型】
    1. 拼写错误：拼音输入错误、形近字错误
    2. 语法错误：的/地/得混用、语序错误、成分残缺
    3. 用词不当：词语搭配错误、专业术语误用
    4. 标点错误：标点缺失、误用或冗余
    5. 语义错误：逻辑矛盾、事实错误
    【输出要求】
    1. 严格按 JSON Schema 输出，不要添加额外说明
    2. 错误位置使用字符索引（从0开始） 
    3. 修正理由需结合上下文解释 
    4. 置信度计算：高确定性错误(0.9+)，需推断错误(0.7-0.9)，不确定(<0.7) 
    型自我评估
"""


class SpellCheckNode(BaseNode):
    name = "spell_check_node"

    def __init__(self):
        super().__init__()  # 调用父类的构造函数
        tools = self._common_tools()
        self.agent = create_agent(
            model=get_llm_client(),
            tools=tools,
            system_prompt=system_prompt,
            response_format=CorrectionResult,
            middleware=[
                ToolRetryMiddleware(
                    max_retries=3,
                    backoff_factor=2.0,
                    initial_delay=1.0,
                ),
                ToolCallLimitMiddleware(
                    tool_name="query_dictionary",
                    thread_limit=5,
                    run_limit=3,
                ),
                ModelCallLimitMiddleware(
                    thread_limit=10,
                    run_limit=5,
                    exit_behavior="end",
                ),
            ]
        )
        self.rouge_scorer = rouge_scorer.RougeScorer(['rougeL'])
    def _common_tools(self):
        # 专有名词验证器
        @tool
        def query_dictionary(word: str) -> str:
            """
                    查询中文词典获取词语的正确用法、近义词和常见搭配。
                    适用于验证疑似错误词汇是否为真实存在的词语。
                    """
            # 模拟词典查询（实际应用中可对接权威词典 API）
            dictionary = {
                "万豪": ("品牌名", "万豪国际酒店集团，非房企名称"),
                "万好万家": ("企业名", "浙江万好万家文化股份有限公司"),
                "东日": ("企业名", "浙江东日股份有限公司"),
                "冬日": ("普通词汇", "冬季的白天，非企业名称")
            }
            result = dictionary.get(word, ("未知词汇", "建议结合上下文判断"))
            return f"词条: {word}\n类型: {result[0]}\n说明: {result[1]}"

        # 高频错误快速拦截器
        @tool
        def check_common_errors(text: str) -> str:
            """
                    检查文本中常见的中文输入错误模式（如拼音相似错误、形近字错误）。
                    """
            # 常见错误模式库：硬编码模式库（维护成本高）
            error_patterns = [
                (r"始曰苯", "使日本", "拼音输入错误"),
                (r"万豪万家", "万好万家", "企业名称混淆"),
                (r"冬日", "东日", "形近字错误（房企名称）"),
                (r"的\b", "地|得", "的/地/得混用（需结合语法判断）"),
                (r"在\b.*?在\b", "", "重复使用'在'字")
            ]
            # 改进方案：外部配置化
            # import json
            # with open("error_patterns.json") as f:
            #     error_patterns = json.load(f)  # 支持热更新

            matches = []
            for pattern, correction, error_type in error_patterns:
                if re.search(pattern, text):
                    matches.append(f"- '{pattern}' 应该修改为 '{correction}' ({error_type})")
                    print("检测到潜在错误模式:\n" + "\n".join(matches))

            if matches:
                return "检测到需要修改的信息为:\n" + "\n".join(matches)
            return "未检测到常见错误模式"

        return [check_common_errors, query_dictionary]

    def _split_long_text(self, question, max_length:int=100):
        """
        按照分隔符对长文本切块，并且每个块的大小保持100以内
        :param question:
        :return:
        """
        sentences = re.split(r'(?<=[。！？；，.,!?])', question)
        chunks = []
        current_chunk = ""

        for sentence in sentences:
            if len(current_chunk) + len(sentence) <= max_length:
                current_chunk += sentence
            else:
                chunks.append(current_chunk)
                current_chunk = sentence

        if current_chunk:
            chunks.append(current_chunk)

        return chunks if len(chunks) > 1 else [question]

    # 用来计算s1变成s2需要删除、修改或者插入多少个字符  sing->singer ->> 2
    def _levenshtein_distance(self, s1: str, s2: str) -> int:
        """计算 Levenshtein 编辑距离"""
        if len(s1) < len(s2):
            return self._levenshtein_distance(s2, s1)

        if len(s2) == 0:
            return len(s1)

        previous_row = range(len(s2) + 1)
        for i, c1 in enumerate(s1):
            current_row = [i + 1]
            for j, c2 in enumerate(s2):
                insertions = previous_row[j + 1] + 1
                deletions = current_row[j] + 1
                substitutions = previous_row[j] + (c1 != c2)
                current_row.append(min(insertions, deletions, substitutions))
            previous_row = current_row

        return previous_row[-1]

    # 计算将s1修改成s2总体的得分
    def _calculate_confidence(self, original: str, corrected: str) -> float:
        """基于 ROUGE-L 和编辑距离计算置信度"""
        if original == corrected:
            return 1.0

        base_confidence = 0.6
        similarity_score = self.rouge_scorer.score(original, corrected).get("rougeL").fmeasure #使用rouge_scorer工具计算两个字符串之间的相似度得分
        edit_distance = self._levenshtein_distance(original, corrected) #计算修改的个数
        edit_ratio = edit_distance / max(len(original), len(corrected)) #计算修改的幅度，占比
        #计算综合评分
        confidence = 1*base_confidence +0.3 * similarity_score - 0.2 * edit_ratio
        return max(0, min(1.0, confidence)) #返回一个0-1之间的分数


    def _merge_chunks(self, chunks, results) -> CorrectionResult:

        merged_text = ""
        merged_errors = []  # 保持为 ErrorDetail 对象列表
        offset = 0

        # 提示：这种业务逻辑代码比较简单，但是对于不太熟悉的建议大家手敲，加强代码训练。
        for chunk, result in zip(chunks, results):
            # 关键：offset基于原始块长度累加，而非修正后长度！
            merged_text += result.corrected_text
            for error in result.errors:
                # 创建新的 ErrorDetail 对象（保持Pydantic验证）
                adjusted_error = ErrorDetail(
                    position=error.position + offset,
                    error_span=error.error_span,
                    error_type=error.error_type,
                    correction=error.correction,
                    reason=error.reason
                )
                merged_errors.append(adjusted_error)

            offset += len(chunk)

        avg_confidence = sum(r.confidence for r in results) / len(results)
        explanation = f"文本被分割为{len(chunks)}个语义块分别纠错，综合置信度:{avg_confidence: .2f}"

        return CorrectionResult(
            original_text="".join(chunks),
            corrected_text=merged_text,
            errors=merged_errors,  # 确保是 ErrorDetail 对象列表
            confidence=avg_confidence,
            explanation=explanation
        )



    def process(self, state:GraphState)->GraphState:
        """
        拼写纠错
        :param state:
        :return:
        """
        question = state.get("question") or ""
        if not question:
            raise ValidationError("用户问题为空！", self.name)
        # 1、先需要考虑长文本切块情况
        chunks  = self._split_long_text(question)

        results = [] #记录每个块纠错后的结果
        # 对每个chunk进行拼写纠错
        for chunk in chunks:
            try:
                # 2、拼写纠错处理逻辑
                response = self.agent.invoke({
                        "messages":[
                            {
                                "role":"user",
                                "content":chunk
                            }
                        ]
                    }
                )
                result = response.get("structured_response")
                """
                {
                    'corrected_text': '我好喜欢你', 
                    'errors': [ErrorDetail(position=2, error_span='喜换', error_type='拼写错误', correction='喜欢', reason='结合“我……你”的表达语境，应为“我好喜欢你”；“换”与“欢”读音相近，疑似输入错误。')], 
                    'explanation': '将“喜换”改为“喜欢”，修正拼音相近导致的错字。', 
                    'confidence': 0.99
                }
                """
                if result is None:
                    continue

                # 3、计算置信度:设置了评分标准，用来衡量当前模型纠错后的结果是否靠谱，防止模型出现幻觉
                # 在这里我们设计了一个评分体系：基础分+“相似度得分”+惩罚系数
                confidence = self._calculate_confidence(chunk, result.corrected_text)
                result.confidence =  min(confidence, result.confidence) #将模型的评分和我们自己设计的评分取最小值
                results.append(result)
            except Exception as e:
                self.log_step(self.name, f"当前块{chunk}拼写纠错失败：{e}")
                continue

        self.log_step(self.name, f"每个块纠错后的结果为：{results}")
        # 4、需要考虑将每个块纠错的结果进行合并
        if len(results) > 1:
            # 合并多个块的结果
            merged_result = self._merge_chunks(chunks, results)
        else:
            merged_result = results[0]
        # 5、返回整体纠错后的结果

        # 5、返回整体纠错后的结果， 使用0.5作为阈值判断
        if merged_result.confidence < 0.5:
            self.log_step(self.name, f"纠错结果置信度太低，不进行纠错，置信度：{merged_result.confidence}")
            return {
                "question": question,
                "corrected_text": question
            }
        else:
            return {
                "question": question,
                "corrected_text": merged_result.corrected_text  # 返回纠错后的内容
            }