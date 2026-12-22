"""
LLM 调用封装模块

提供统一的 LLM 调用接口，支持多提供商切换（OpenAI / DeepSeek / 通义等）。
使用方式：
    llm = LLMClient(provider="deepseek")
    response = await llm.chat(messages=[{"role": "user", "content": "你好"}])
"""

import os
import re
import asyncio
from typing import List, Dict, Any, Optional, AsyncGenerator

import httpx
from openai import AsyncOpenAI


class LLMClient:
    """统一的大语言模型调用客户端"""

    def __init__(self, provider: str = "openai", config: Optional[Dict] = None):
        """
        Args:
            provider: 模型提供商名称，对应 config.yaml 中的 key
            config: 该提供商的完整配置字典
        """
        self.provider = provider
        self.config = config or {}
        self._client: Optional[AsyncOpenAI] = None
        self._ark_client = None

    def _get_api_key(self) -> str:
        """从环境变量或配置中获取 API Key"""
        raw_key = self.config.get("api_key", "")
        # 支持 ${ENV_VAR} 语法
        match = re.match(r"\$\{(.+)\}", raw_key)
        if match:
            env_var = match.group(1)
            key = os.getenv(env_var, "")
            if not key:
                raise ValueError(f"环境变量 {env_var} 未设置")
            return key
        return raw_key

    def _get_client(self) -> AsyncOpenAI:
        """懒加载 OpenAI 兼容客户端"""
        if self._client is None:
            self._client = AsyncOpenAI(
                api_key=self._get_api_key(),
                base_url=self.config.get("base_url"),
                timeout=httpx.Timeout(self.config.get("timeout", 30)),
            )
        return self._client

    def _get_ark_client(self):
        """懒加载豆包官方 SDK 客户端"""
        if self._ark_client is None:
            try:
                from volcenginesdkarkruntime import Ark
            except ImportError:
                raise RuntimeError("使用豆包(doubao)需要安装: pip install --upgrade 'volcengine-python-sdk[ark]'")
            self._ark_client = Ark(api_key=self._get_api_key())
        return self._ark_client

    async def chat(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        stream: bool = False,
    ) -> str:
        """
        非流式对话

        Args:
            messages: 消息列表，格式 [{"role": "user", "content": "..."}, ...]
            model: 覆盖默认模型
            temperature: 覆盖默认温度
            max_tokens: 覆盖默认最大token
            stream: 是否流式输出（当前仅支持非流式）

        Returns:
            模型生成的文本回复
        """
        model = model or self.config.get("model", "gpt-4o-mini")
        temperature = temperature if temperature is not None else self.config.get("temperature", 0.7)
        max_tokens = max_tokens or self.config.get("max_tokens", 1024)

        # 豆包使用官方 SDK（解决 OpenAI 兼容接口超时问题）
        if self.provider == "doubao":
            return await self._chat_doubao(messages, model, temperature, max_tokens)

        # 其他提供商使用 OpenAI 兼容接口
        client = self._get_client()
        params = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        try:
            response = await client.chat.completions.create(**params)
            return response.choices[0].message.content or ""
        except Exception as e:
            raise RuntimeError(f"LLM 调用失败 [{self.provider}]: {e}")

    async def chat_stream(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> AsyncGenerator[str, None]:
        """
        流式对话，逐字 yield 文本片段

        适用于 OpenAI 兼容接口（通义千问、DeepSeek、OpenAI等）。
        豆包暂不支持流式（会降级为非流式）。
        """
        model = model or self.config.get("model", "gpt-4o-mini")
        temperature = temperature if temperature is not None else self.config.get("temperature", 0.7)
        max_tokens = max_tokens or self.config.get("max_tokens", 1024)

        # 豆包不支持异步流式，降级为非流式后逐字 yield
        if self.provider == "doubao":
            full_text = await self._chat_doubao(messages, model, temperature, max_tokens)
            # 模拟流式：按句子拆分逐段 yield
            import re as _re
            chunks = _re.split(r'([。！？\n])', full_text)
            for i in range(0, len(chunks) - 1, 2):
                yield chunks[i] + (chunks[i + 1] if i + 1 < len(chunks) else '')
            if chunks and chunks[-1]:
                yield chunks[-1]
            return

        # OpenAI 兼容流式
        client = self._get_client()
        params = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": True,
        }

        try:
            stream_resp = await client.chat.completions.create(**params)
            async for chunk in stream_resp:
                delta = chunk.choices[0].delta.content
                if delta:
                    yield delta
        except Exception as e:
            raise RuntimeError(f"LLM 流式调用失败 [{self.provider}]: {e}")

    async def _chat_doubao(
        self,
        messages: List[Dict[str, str]],
        model: str,
        temperature: float,
        max_tokens: int,
    ) -> str:
        """使用豆包官方 SDK 进行对话（在异步线程中执行同步调用）"""
        ark = self._get_ark_client()

        def _call():
            return ark.chat.completions.create(
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )

        try:
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(None, _call)
            return response.choices[0].message.content or ""
        except Exception as e:
            raise RuntimeError(f"LLM 调用失败 [doubao]: {e}")

    async def embed(self, texts: List[str]) -> List[List[float]]:
        """
        文本向量化（如提供商支持）

        Returns:
            向量列表
        """
        client = self._get_client()
        model = self.config.get("embedding_model", "text-embedding-3-small")

        try:
            response = await client.embeddings.create(model=model, input=texts)
            return [item.embedding for item in response.data]
        except Exception as e:
            raise RuntimeError(f"Embedding 调用失败 [{self.provider}]: {e}")


class LLMFactory:
    """LLM 客户端工厂，根据配置创建对应客户端"""

    def __init__(self, config: Dict):
        self.config = config

    def get_client(self, provider: Optional[str] = None) -> LLMClient:
        """
        获取指定提供商的 LLM 客户端

        Args:
            provider: 提供商名称，默认使用配置中的 default_provider
        """
        provider = provider or self.config.get("default_provider", "openai")
        providers_cfg = self.config.get("providers", {})

        if provider not in providers_cfg:
            raise ValueError(f"未知的 LLM 提供商: {provider}，可用: {list(providers_cfg.keys())}")

        return LLMClient(provider=provider, config=providers_cfg[provider])


# ==================== 模块测试 ====================
if __name__ == "__main__":
    import asyncio

    async def test():
        # 示例：测试 LLMClient（需要设置环境变量）
        client = LLMClient(provider="deepseek", config={
            "api_key": "${DEEPSEEK_API_KEY}",
            "base_url": "https://api.deepseek.com/v1",
            "model": "deepseek-chat",
        })
        resp = await client.chat(messages=[{"role": "user", "content": "你好，请介绍江西的景德镇"}])
        print(resp)

    asyncio.run(test())
