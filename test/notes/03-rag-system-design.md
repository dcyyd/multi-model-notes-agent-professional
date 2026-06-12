# RAG 系统设计与实现

> **标签**：#RAG #LLM #向量检索 #AI工程
> **创建时间**：2026-06-12

## 一、什么是 RAG

**RAG（Retrieval-Augmented Generation，检索增强生成）** 是一种将外部知识库检索与 LLM 生成相结合的技术框架。其核心思想是：

> 在 LLM 生成答案前，先从知识库中检索与问题相关的上下文，作为 prompt 的一部分输入 LLM，从而让 LLM 基于真实资料回答，减少幻觉（hallucination）。

## 二、为什么需要 RAG

| 痛点 | RAG 的解决方案 |
|------|---------------|
| LLM 知识有截止日期 | 实时检索最新文档 |
| LLM 产生幻觉 | 强制基于检索结果回答 |
| 私有数据无法训练 LLM | 通过检索注入领域知识 |
| 答案不可溯源 | 提供引用来源 |
| 上下文窗口有限 | 精准检索关键片段 |

## 三、RAG 系统的核心组成

```
┌────────────────────────────────────────────────────────────┐
│  RAG Pipeline                                              │
│                                                            │
│  ① Query ─→ ② Embed ─→ ③ Retrieve ─→ ④ Rerank ─→ ⑤ Prompt│
│                                          ↑                 │
│                              ┌───────────┴──────┐          │
│                              │  Knowledge Base  │          │
│                              │  (Vector Index)  │          │
│                              └──────────────────┘          │
│                                                            │
│  ⑥ LLM Generate ─→ ⑦ Post-process ─→ ⑧ Response           │
└────────────────────────────────────────────────────────────┘
```

### 3.1 文档预处理（Indexing Pipeline）

```python
from langchain.text_splitter import RecursiveCharacterTextSplitter
from sentence_transformers import SentenceTransformer
import chromadb

# 1. 文档分块
splitter = RecursiveCharacterTextSplitter(
    chunk_size=512,        # 每块最大字符数
    chunk_overlap=64,      # 块之间重叠字符数
    separators=["\n\n", "\n", "。", "！", "？", " ", ""]
)
chunks = splitter.split_documents(docs)

# 2. 向量化
encoder = SentenceTransformer('BAAI/bge-m3')
embeddings = encoder.encode([c.page_content for c in chunks])

# 3. 存入向量数据库
client = chromadb.PersistentClient(path="./chroma_db")
collection = client.create_collection("knowledge")
collection.add(
    ids=[str(i) for i in range(len(chunks))],
    documents=[c.page_content for c in chunks],
    embeddings=embeddings.tolist(),
    metadatas=[c.metadata for c in chunks]
)
```

### 3.2 检索增强生成（Query Pipeline）

```python
def rag_query(question: str, top_k: int = 5) -> str:
    # ① 向量化问题
    q_emb = encoder.encode([question])[0]

    # ② 向量检索
    results = collection.query(
        query_embeddings=[q_emb.tolist()],
        n_results=top_k
    )

    # ③ 构造 prompt
    context = "\n\n".join(results['documents'][0])
    prompt = f"""基于以下参考资料回答用户问题。
如果参考资料不足以回答问题，请直接说"我不知道"。

参考资料：
{context}

用户问题：{question}

回答："""

    # ④ 调用 LLM
    response = llm.invoke(prompt)
    return response.content
```

## 四、关键参数与调优

### 4.1 分块策略（Chunking）

| 策略 | 适用场景 | 优缺点 |
|------|---------|--------|
| 固定长度分块 | 通用场景 | 简单但可能切碎语义 |
| 句子分块 | 短文本 | 保留句子完整性 |
| 段落分块 | 长文章 | 保留段落结构 |
| 递归分块 | 复杂文档 | 多级分隔符，自适应 |
| 语义分块 | 高质量需求 | 按语义切分但慢 |

### 4.2 检索策略对比

| 方法 | 原理 | 优点 | 缺点 |
|------|------|------|------|
| 向量检索 | 语义相似度 | 召回率高 | 精确匹配差 |
| 关键词检索 (BM25) | TF-IDF + 词频 | 精确匹配 | 语义理解差 |
| 混合检索 (Hybrid) | 向量 + BM25 加权 | 兼具两者优点 | 调参复杂 |
| HyDE | 生成假设文档再检索 | 解决 query-document 鸿沟 | 速度慢 |

```python
# 混合检索示例（向量 + BM25）
def hybrid_search(query, alpha=0.7):
    # 向量检索
    vector_results = vector_search(query, top_k=20)
    vector_scores = {r.id: r.score for r in vector_results}

    # BM25 检索
    bm25_results = bm25_search(query, top_k=20)
    bm25_scores = {r.id: r.score for r in bm25_results}

    # 归一化 + 加权融合
    all_ids = set(vector_scores) | set(bm25_scores)
    final_scores = {}
    for id_ in all_ids:
        v = normalize(vector_scores.get(id_, 0))
        b = normalize(bm25_scores.get(id_, 0))
        final_scores[id_] = alpha * v + (1 - alpha) * b

    return sorted(final_scores.items(), key=lambda x: -x[1])[:top_k]
```

### 4.3 重排序（Reranking）

初检后用更强模型精排，提升 Top-K 质量。

```python
from sentence_transformers import CrossEncoder

reranker = CrossEncoder('BAAI/bge-reranker-v2-m3')

def rerank(query, candidates, top_k=5):
    pairs = [[query, c.content] for c in candidates]
    scores = reranker.predict(pairs)
    ranked = sorted(zip(candidates, scores), key=lambda x: -x[1])
    return [r[0] for r in ranked[:top_k]]
```

## 五、高级 RAG 模式

### 5.1 多跳检索（Multi-hop RAG）

处理需要多次推理的复杂问题。

```python
def multi_hop_rag(question, max_hops=3):
    context = []
    for hop in range(max_hops):
        sub_query = decompose(question, context)  # LLM 拆解子问题
        new_docs = retrieve(sub_query, top_k=3)
        context.extend(new_docs)
        if is_sufficient(question, context):
            break
    return generate(question, context)
```

### 5.2 Self-RAG

让 LLM 自我评估检索必要性。

```
[Retrieve?] → Yes → [Retrieve] → [IsRel?] → [IsSup?] → [IsUse?] → Output
              No ──────────────────────────────────────→ Direct Output
```

### 5.3 Agentic RAG

引入 Agent 决策：何时检索、检索什么、是否需要工具调用。

## 六、评估指标

### 6.1 检索质量

- **Recall@K**：前 K 个结果中包含相关文档的比例
- **MRR (Mean Reciprocal Rank)**：首个相关结果排名的倒数平均值
- **NDCG**：归一化折损累计增益

### 6.2 生成质量

- **Faithfulness**：答案是否忠于检索内容
- **Answer Relevancy**：答案与问题的相关度
- **Context Precision/Recall**：上下文的精确率和召回率

```python
# RAGAS 评估示例
from ragas import evaluate
from ragas.metrics import faithfulness, answer_relevancy, context_precision

result = evaluate(
    dataset,
    metrics=[faithfulness, answer_relevancy, context_precision]
)
print(result)
```

## 七、实战案例：多模型笔记 RAG 系统

本项目采用以下技术栈：

| 模块 | 选型 | 理由 |
|------|------|------|
| 文档解析 | PyMuPDF, python-docx | 支持 PDF/Word |
| 分块 | LangChain RecursiveSplitter | 通用性好 |
| Embedding | BAAI/bge-m3 | 中文支持优秀 |
| 向量库 | ChromaDB | 轻量、嵌入式 |
| LLM | Qwen / DeepSeek | 中文能力强 |
| 框架 | LangChain + FastAPI | 生态完善 |

## 八、关键要点总结

1. **分块质量决定上限**：选合适 chunk_size（512-1024）和 overlap（10-20%）
2. **混合检索优于单一检索**：向量 + BM25 互补
3. **Reranking 显著提升 Top-K 质量**：用 Cross-Encoder 精排
4. **Prompt 设计关键**：明确指示"基于参考资料回答，不知道就说不知道"
5. **建立评估闭环**：用 RAGAS 等框架持续监控质量

## 九、参考资料

- Lewis et al. (2020). *Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks*
- Gao et al. (2023). *Retrieval-Augmented Generation for Large Language Models: A Survey*
- LangChain 文档：<https://python.langchain.com/>
- RAGAS 评估框架：<https://docs.ragas.io/>
- BGE Embedding：<https://huggingface.co/BAAI/bge-m3>
