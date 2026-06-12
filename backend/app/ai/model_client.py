from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator
from typing import Any

import httpx

from app.core.config import settings
from app.services.system_config_service import system_config_service


class OpenAICompatibleStreamer:
    def __init__(self, *, base_url: str, api_key: str, model: str, provider: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.provider = provider

    async def stream_chat(self, messages: list[dict[str, str]], temperature: float = 0.3) -> AsyncIterator[str]:
        if not self.api_key:
            async for token in self._fallback_stream(messages):
                yield token
            return

        url = f"{self.base_url}/chat/completions"
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "stream": True,
        }
        async with httpx.AsyncClient(timeout=60) as client:
            async with client.stream("POST", url, headers=headers, json=payload) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    line = line.strip()
                    if not line or not line.startswith("data:"):
                        continue
                    data = line.removeprefix("data:").strip()
                    if data == "[DONE]":
                        break
                    try:
                        obj = json.loads(data)
                        delta = obj.get("choices", [{}])[0].get("delta", {})
                        token = delta.get("content") or ""
                        if token:
                            yield token
                    except json.JSONDecodeError:
                        continue

    async def _fallback_stream(self, messages: list[dict[str, str]]) -> AsyncIterator[str]:
        user_text = "\n".join(m.get("content", "") for m in messages if m.get("role") == "user")
        content = self._fallback_answer(user_text)
        for char in content:
            await asyncio.sleep(0.006)
            yield char

    def _fallback_answer(self, user_text: str) -> str:
        if "无可用私有知识片段" in user_text:
            return "当前私有知识库中没有足够信息回答该问题。"
        if "【私有知识片段】" in user_text:
            return (
                "以下回答基于当前检索到的私有知识片段生成：\n\n"
                "1. 系统已完成本地知识库检索与混合重排。\n"
                "2. 当前未配置真实大模型 API Key，因此返回本地降级流式结果。\n"
                "3. 配置后台系统参数中的 QWEN_API_KEY 或 DEEPSEEK_API_KEY 后，将自动切换为真实模型流式回答。"
            )
        return (
            "这是本地降级流式输出：当前未配置模型 API Key。"
            "你可以先体验 SSE 打字机效果、权限分离、管理后台、文档入库、Chroma 检索和用户隔离；"
            "配置密钥后即可获得真实 AI 生成结果。"
        )


class MultiModelClient:
    def init(self) -> None:
        # 保持生命周期初始化入口；实际调用时每次从后台配置中心读取最新配置。
        self.ready = True

    async def _streamer(self, provider: str) -> OpenAICompatibleStreamer:
        if provider == "deepseek":
            return OpenAICompatibleStreamer(
                base_url=await system_config_service.get_value("deepseek_base_url", settings.deepseek_base_url),
                api_key=await system_config_service.get_value("deepseek_api_key", settings.deepseek_api_key),
                model=await system_config_service.get_value("deepseek_chat_model", settings.deepseek_chat_model),
                provider="deepseek",
            )
        return OpenAICompatibleStreamer(
            base_url=await system_config_service.get_value("qwen_base_url", settings.qwen_base_url),
            api_key=await system_config_service.get_value("qwen_api_key", settings.qwen_api_key),
            model=await system_config_service.get_value("qwen_chat_model", settings.qwen_chat_model),
            provider="qwen",
        )

    async def stream(self, provider: str, messages: list[dict[str, str]], temperature: float = 0.3) -> AsyncIterator[str]:
        streamer = await self._streamer(provider)
        async for token in streamer.stream_chat(messages, temperature=temperature):
            yield token


model_client = MultiModelClient()
