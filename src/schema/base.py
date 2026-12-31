"""
这个是所有节点的基座基点，提供所有节点的共性问题：
1. 节点名称
2. 日志的输出
3. 配置信息
4. 异常处理
"""
from abc import ABC, abstractmethod
from typing import TypeVar
from src.schema.config import get_config
from src.schema.exceptions import ProcessError
import logging


T = TypeVar("T") #类似于Any

class BaseNode(ABC):
    name: str = "base_node" #节点名称，子类可以覆盖

    def __init__(self, config=None):
        self.config = config  or get_config() #配置信息
        self.logger = logging.getLogger(f"{self.name}") #日志对象

    def __call__(self, state:T)->T:
        try:
            self.logger.info(f"------{self.name} 开始执行---------")
            result = self.process(state)
            self.logger.info(f"------{self.name} 执行完成---------")
            return result
        except ProcessError as e:
            raise e
        except Exception as e:
            self.logger.error(f"节点执行失败，错误信息为{e}")
            raise ProcessError(
                message=f"节点执行失败，错误信息为{e}",
                node_name=self.name,
                cause=e
            )


    def log_step(self, step_name:str, message:str):
        """
        日志输出
        :param step_name:
        :param message:
        :return:
        """
        msg= f"{step_name}"
        if message:
            msg += f": {message}"
        self.logger.info(msg)


    @abstractmethod
    def process(self, state:T):
        """每个节点需要处理的个性问题"""
        pass

#配置日志级别的
def setup_logging(level=logging.INFO):
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S',
    )

class SubNode(BaseNode):
    def process(self):
        print("sub node process")

if __name__ == '__main__':
    sub_node = SubNode()
    #sub_node.process():个性问题
    sub_node() # 执行__call__方法 共性问题+个性问题