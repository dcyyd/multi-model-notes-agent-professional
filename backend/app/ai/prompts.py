from __future__ import annotations


def rag_system_prompt() -> str:
    return (
        "你是私有知识库问答助手。必须严格基于用户提供的【私有知识片段】回答。"
        "如果知识片段不足以回答，请明确说：'当前私有知识库中没有足够信息回答该问题'。"
        "不要编造来源，不要使用外部知识补充事实。回答要结构化、准确、简洁。"
    )


def editor_prompt(task: str, content: str, selected_text: str, target_language: str) -> list[dict[str, str]]:
    target = selected_text.strip() or content.strip()
    task_map = {
        "polish": "请润色下面文本，保持原意，提升表达质量，直接输出润色结果。",
        "continue": "请基于下面文本自然续写，保持上下文一致，直接输出续写内容。",
        "summarize": "请总结下面文本，输出要点式摘要。",
        "translate": f"请把下面文本翻译为{target_language}，只输出翻译结果。",
    }
    instruction = task_map.get(task, "请处理下面文本，并直接输出结果。")
    return [
        {"role": "system", "content": "你是专业写作与知识管理助手，输出必须清晰、可直接复制使用。"},
        {"role": "user", "content": f"{instruction}\n\n---\n{target}"},
    ]


def rag_messages(question: str, contexts: list[dict]) -> list[dict[str, str]]:
    if not contexts:
        context_text = "无可用私有知识片段。"
    else:
        blocks = []
        for i, item in enumerate(contexts, start=1):
            meta = item.get("metadata", {})
            title = meta.get("title", "未知来源")
            blocks.append(f"[片段{i}] 来源：{title}\n{item.get('content', '')}")
        context_text = "\n\n".join(blocks)
    return [
        {"role": "system", "content": rag_system_prompt()},
        {"role": "user", "content": f"【私有知识片段】\n{context_text}\n\n【用户问题】\n{question}"},
    ]
