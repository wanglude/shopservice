import logging
import json
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv
from src.schema.config import get_config
from src.schema.base import setup_logging
import re

load_dotenv()
config = get_config()
setup_logging()
logger = logging.getLogger(__name__)

cache_llm_client = {} # 存储已经构建好的模型对象

def get_llm_client(mode_name: str = None, response_format: bool = False):
    """
    Returns: 返回LLM客户端对象
    # OpenAI: LangChain LangGraph(集成OpenAI)
    缓存的对象是：client
    缓存的key: 不同的节点用不同的模型以及同一个节点用不同响应格式
    """

    # 1. 获取模型的名字
    model_name = mode_name or config.default_model
    # api_key = os.getenv('OPENAI_API_KEY') config.api_key
    api_key = config.model_api_key
    # api_base = os.getenv('OPENAI_BASE_URL')
    base_url = config.model_base_url

    cache_key = (mode_name, response_format)  # 复合缓存key(a,b)

    # 2. 缓存命中 直接返回
    if cache_key in cache_llm_client:
        return cache_llm_client[cache_key]

    # 3. 返回的内容格式
    model_kwargs = {}
    if response_format:
        model_kwargs['response_format'] = {"type": "json_object"}
    try:
        # 4. 定义模型实例
        #gpt-6 : temperature, enable_thinking
        client = ChatOpenAI(
            model_name=model_name,
            openai_api_key=api_key,
            openai_api_base=base_url,
            model_kwargs=model_kwargs,
            reasoning_effort="none"
        )

        # 5. 同步数据
        cache_llm_client[cache_key] = client

        # 6. 返回
        return client
    except Exception as e:
        logger.error(f"LLM客户端创建失败,原因:{str(e)}")
        return None


def extract_json_from_markdown(content: str) -> str:
    """
    从可能包含 Markdown 代码块标记的字符串中提取纯 JSON 内容
    """
    # 使用正则表达式匹配第一个 '{' 到最后一个 '}' 之间的所有内容
    # re.DOTALL 确保 '.' 可以匹配换行符
    match = re.search(r'\{.*\}', content, re.DOTALL)
    if match:
        return match.group(0)

    # xxxxxx:```json  xxxxx  ```
    # 如果没有找到 {}，尝试清理 markdown 标记
    clean_content = re.sub(r'^```(?:json)?\s*|\s*```$', '', content.strip(), flags=re.MULTILINE)
    return clean_content


if __name__ == '__main__':
    llm_client = get_llm_client()
    result = llm_client.invoke("请给我讲一个程序员能听懂的笑话,返回json格式：{\"key\":\"value\"}")
    print(result.content) #直接显示模型的回复结果

    clean_json_str = extract_json_from_markdown(result.content) #提取模型回复结果中的json内容
    json_object = json.loads(clean_json_str)  # 将Json字符串转换为Json对象
    print(json_object)