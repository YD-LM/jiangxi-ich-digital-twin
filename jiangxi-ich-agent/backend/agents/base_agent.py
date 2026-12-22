"""
基础 Agent 类

所有 Agent 的抽象基类，定义通用接口。
子类需实现：
- run(): 核心处理逻辑
- prepare_context(): 上下文准备（可选）
- format_response(): 响应格式化（可选）

使用方式：
    class GuideAgent(BaseAgent):
        async def run(self, user_input, history, **kwargs):
            # 实现导览逻辑
            return "导览回复"
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional

from core.llm import LLMClient
from core.prompt_manager import PromptManager


class BaseAgent(ABC):
    """
    Agent 抽象基类
    """

    def __init__(
        self,
        name: str,
        description: str,
        llm_client: LLMClient,
        prompt_manager: PromptManager,
    ):
        self.name = name
        self.description = description
        self.llm = llm_client
        self.prompt_manager = prompt_manager

    @abstractmethod
    async def run(
        self,
        user_input: str,
        history: List[Dict[str, str]],
        **kwargs
    ) -> str:
        """
        执行 Agent 核心逻辑

        Args:
            user_input: 当前用户输入
            history: 历史对话上下文
            **kwargs: 扩展参数

        Returns:
            Agent 生成的回复文本
        """
        pass

    async def prepare_context(
        self, user_input: str, **kwargs
    ) -> Optional[str]:
        """
        准备上下文（如知识库检索结果）

        子类可覆盖此方法以实现自定义上下文准备。
        默认返回 None（无额外上下文）。
        """
        return None

    def format_response(self, raw_response: str, **kwargs) -> str:
        """
        格式化最终响应

        子类可覆盖此方法以实现响应后处理（如添加引用、格式化列表等）。
        """
        return raw_response.strip()

    def build_messages(
        self,
        system_prompt: str,
        history: List[Dict[str, str]],
        user_input: str,
        context: Optional[str] = None,
    ) -> List[Dict[str, str]]:
        """
        构建 messages 列表（复用 PromptManager 的逻辑）
        """
        return self.prompt_manager.build_messages(
            system_prompt=system_prompt,
            history=history,
            user_input=user_input,
            context=context,
        )

    async def call_llm(
        self,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> str:
        """
        调用 LLM 的便捷方法
        """
        return await self.llm.chat(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )

    def __repr__(self):
        return f"<{self.__class__.__name__} name={self.name}>"
