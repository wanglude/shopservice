"""
1。定义同一的异常错误逻辑，便于后述维护
2。定义各种需要的异常类，便于后续的扩展
"""

class ProcessError(Exception):
    """提供同一的异常处理类"""
    def __init__(self, message: str, node_name: str = "", cause: Exception =None):
        super().__init__(message)
        self.node_name = node_name
        self.cause = cause

    def __str__(self):
        parts = []
        if self.node_name:
            parts.append(f"[{self.node_name}]") # 添加节点名称

        parts.append(super().__str__()) # message消息

        if self.cause:
            parts.append(f"(原因: {self.cause})") # 错误原因
        return " ".join(parts) # 返回拼接后的字符串

class ConfigurationError(ProcessError):
    """配置错误：环境变量缺失或配置值无效"""
    pass

class FileProcessingError(ProcessError):
    """文件处理错误：文件不存在、格式错误、读写失败"""
    pass

class EmbeddingError(ProcessError):
    """向量化错误：模型调用失败、向量生成异常"""
    pass

class LLMError(ProcessError):
    """LLM 调用错误：API 调用失败、响应解析失败"""
    pass

class StorageError(ProcessError):
    """存储错误：数据库操作失败"""
    pass

class MilvusError(StorageError):
    """Milvus 存储错误"""
    pass

class Neo4jError(StorageError):
    """Neo4j 存储错误"""
    pass

class MySQLError(StorageError):
    """MySQL 存储错误"""
    pass

class ValidationError(ProcessError):
    """数据验证错误：输入数据不符合预期"""
    pass

if __name__ == "__main__":
    try:
        raise MilvusError("Milvus连接失败", "MilvusNode") # 抛出异常
    except MilvusError as e:
        print(e)