from __future__ import annotations

from dataclasses import dataclass


@dataclass
class RouteDecision:
    model_provider: str
    reason: str


class ModelRouter:
    """双模型调度：简单文本任务默认千问，推理/代码/RAG 默认 DeepSeek。"""

    deepseek_keywords = {
        "推理", "证明", "代码", "bug", "复杂", "架构", "算法", "rag", "检索", "源码", "debug", "复杂分析"
    }
    qwen_tasks = {"polish", "summarize", "translate", "continue", "chat"}

    def route(self, *, task_type: str, text: str, manual_model: str = "auto") -> RouteDecision:
        manual_model = (manual_model or "auto").lower()
        if manual_model in {"qwen", "deepseek"}:
            return RouteDecision(manual_model, "用户手动指定模型")

        lowered = text.lower()
        if task_type in {"rag", "reasoning", "code"}:
            return RouteDecision("deepseek", "RAG/推理/代码任务优先使用 DeepSeek")
        if len(text) > 600:
            return RouteDecision("deepseek", "输入较长，需要更强推理与整合能力")
        if any(keyword in lowered for keyword in self.deepseek_keywords):
            return RouteDecision("deepseek", "命中复杂任务关键词")
        if task_type in self.qwen_tasks:
            return RouteDecision("qwen", "文本处理/对话类任务优先使用通义千问")
        return RouteDecision("qwen", "默认使用通义千问")


model_router = ModelRouter()
