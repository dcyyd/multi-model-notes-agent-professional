# 向量数据库选型指南

**文档编号**：DOC-2026-002
**版本**：v1.0
**发布日期**：2026-06-12
**文档类型**：技术评估报告
**适用范围**：RAG 系统、推荐系统、语义搜索等场景

---

## 目录

1. [背景与目标](#1-背景与目标)
2. [核心概念](#2-核心概念)
3. [主流向量数据库对比](#3-主流向量数据库对比)
4. [关键评估维度](#4-关键评估维度)
5. [选型决策树](#5-选型决策树)
6. [性能基准测试方法](#6-性能基准测试方法)
7. [最佳实践](#7-最佳实践)
8. [参考资料](#8-参考资料)

---

## 1. 背景与目标

随着深度学习与 LLM 的广泛应用，向量检索已成为现代 AI 系统的核心组件之一。选择合适的向量数据库对系统性能、可扩展性和成本有重大影响。

本文旨在为技术决策者提供系统化的向量数据库选型方法，涵盖主流产品的能力对比、关键评估维度、决策框架及性能测试方法。

## 2. 核心概念

### 2.1 什么是向量检索

向量检索是指在**高维向量空间**中查找与查询向量最相似的 K 个向量的过程。

```
查询向量 q → 索引结构 → 返回 Top-K 最相似向量
                              ↓
                          相似度计算
```

### 2.2 相似度度量

| 度量 | 公式 | 取值范围 | 适用场景 |
|------|------|---------|---------|
| 余弦相似度 | `cos(θ) = A·B / (||A||·||B||)` | [-1, 1] | 文本语义 |
| 欧氏距离 | `d = √Σ(A_i - B_i)²` | [0, ∞) | 图像特征 |
| 内积 (IP) | `<A, B> = ΣA_i·B_i` | (-∞, ∞) | 已归一化向量 |
| 曼哈顿距离 | `d = Σ|A_i - B_i|` | [0, ∞) | 稀疏向量 |

### 2.3 索引算法

| 算法 | 时间复杂度 | 召回率 | 适用规模 |
|------|----------|--------|---------|
| 暴力搜索 (Flat) | O(N) | 100% | < 10万 |
| IVF (倒排文件) | O(√N) | 95%+ | 10万-1亿 |
| HNSW (图) | O(log N) | 98%+ | 10万-1亿 |
| PQ (乘积量化) | O(N/k) | 90%+ | 内存敏感 |
| ScaNN (Google) | O(log N) | 99%+ | 亿级 |
| DiskANN (微软) | O(log N) | 99%+ | 10亿+ |

## 3. 主流向量数据库对比

### 3.1 概览

| 数据库 | 类型 | 开源 | 部署方式 | 适用规模 |
|--------|------|------|---------|---------|
| **ChromaDB** | 嵌入式 | ✅ | Embedded | 百万级 |
| **FAISS** | 库 | ✅ | Embedded | 亿级 |
| **Milvus** | 独立服务 | ✅ | 集群 | 10亿+ |
| **Qdrant** | 独立服务 | ✅ | 集群 | 亿级 |
| **Weaviate** | 独立服务 | ✅ | 集群 | 亿级 |
| **Pinecone** | SaaS | ❌ | 托管 | 10亿+ |
| **pgvector** | PG 扩展 | ✅ | 嵌入式 | 千万级 |
| **Elasticsearch** | 引擎扩展 | ✅ | 集群 | 亿级 |

### 3.2 详细对比

#### ChromaDB

```python
import chromadb
client = chromadb.PersistentClient(path="./db")
collection = client.get_or_create_collection("docs")
collection.add(ids=["1"], documents=["hello"], embeddings=[[0.1, 0.2, ...]])
results = collection.query(query_embeddings=[[0.1, 0.2, ...]], n_results=5)
```

**特点**：
- ✅ 极易上手，API 简洁
- ✅ 嵌入式，无需独立服务
- ✅ Python 生态友好
- ❌ 大规模性能一般
- ❌ 高级特性少

**适用**：原型开发、小规模 RAG

#### Milvus

```python
from pymilvus import MilvusClient
client = MilvusClient(uri="http://localhost:19530")
client.create_collection("docs", dimension=768)
client.insert("docs", [{"id": 1, "vector": [0.1, 0.2, ...], "text": "hello"}])
results = client.search("docs", data=[[0.1, 0.2, ...]], limit=5)
```

**特点**：
- ✅ 亿级数据，分布式架构
- ✅ 多种索引（HNSW/IVF/DiskANN）
- ✅ 完善的可观测性
- ❌ 部署运维复杂
- ❌ 资源消耗大

**适用**：企业级大规模生产

#### Qdrant

```rust
let client = qdrant_client::QdrantClient::from_url("http://localhost:6334").build()?;
client.search_points(SearchPoints {
    collection_name: "docs".to_string(),
    vector: vec![0.1, 0.2, ...],
    limit: 5,
    ..Default::default()
}).await?;
```

**特点**：
- ✅ Rust 编写，性能优异
- ✅ 丰富的过滤能力（payload filtering）
- ✅ 易于部署（单二进制）
- ✅ 客户端支持丰富

**适用**：需要复杂过滤的中等规模

#### FAISS

```python
import faiss
index = faiss.IndexFlatL2(768)
index.add(vectors)
distances, indices = index.search(query, k=5)
# 高级：HNSW + PQ
index = faiss.IndexHNSWFlat(768, 32)
```

**特点**：
- ✅ Meta 出品，算法最全
- ✅ 极致性能
- ❌ 仅是库，无服务、无持久化（需自己实现）
- ❌ 无元数据过滤

**适用**：研究、定制化场景

### 3.3 能力矩阵

| 能力 | Chroma | FAISS | Milvus | Qdrant | Weaviate | pgvector |
|------|--------|-------|--------|--------|----------|----------|
| 嵌入式 | ✅ | ✅ | ❌ | ❌ | ❌ | ✅ |
| 分布式 | ❌ | ❌ | ✅ | ✅ | ✅ | ❌ |
| 元数据过滤 | ⚠️ | ❌ | ✅ | ✅ | ✅ | ✅ |
| 混合检索 | ❌ | ❌ | ✅ | ✅ | ✅ | ✅ |
| GPU 加速 | ❌ | ✅ | ✅ | ❌ | ❌ | ❌ |
| 多租户 | ❌ | ❌ | ✅ | ✅ | ✅ | ⚠️ |
| 备份恢复 | ⚠️ | ❌ | ✅ | ✅ | ✅ | ✅ |

## 4. 关键评估维度

### 4.1 性能（Performance）

- **QPS (Queries Per Second)**：每秒查询数
- **P50/P95/P99 延迟**：分位数响应时间
- **Recall@K**：检索召回率
- **吞吐量**：导入数据速度（VPS）

### 4.2 功能（Features）

- 支持的索引类型
- 元数据过滤能力
- 混合检索（向量 + 关键词）
- 多模态支持
- 实时更新

### 4.3 可运维性（Operability）

- 部署复杂度
- 监控指标
- 水平扩展能力
- 备份恢复
- 社区与文档

### 4.4 成本（Cost）

- 服务器资源（CPU/内存/磁盘）
- 运维人力
- License 费用
- 托管服务费用

## 5. 选型决策树

```
                    你的数据规模是多少？
                            │
              ┌─────────────┼─────────────┐
              ↓             ↓             ↓
           < 10万        10万-1亿      > 1亿
              │             │             │
              ↓             ↓             ↓
         Chroma/        Milvus/        Milvus/
         pgvector       Qdrant         Pinecone
              │             │             │
              ↓             ↓             ↓
       需要复杂查询？   需要极致性能？  云托管？
            │              │              │
       ┌────┴────┐    ┌───┴───┐         ↓
       ↓         ↓    ↓       ↓     Pinecone
    pgvector   Qdrant FAISS  Milvus
```

### 5.1 场景化建议

| 场景 | 推荐 | 理由 |
|------|------|------|
| 原型/MVP | Chroma | 上手快，零运维 |
| 中小 RAG（百万级）| Qdrant | 性能好，部署简单 |
| 大规模推荐 | Milvus | 分布式成熟 |
| 学术研究 | FAISS | 算法最全 |
| 已有 PG 业务 | pgvector | 复用基础设施 |
| 无运维团队 | Pinecone | 全托管 |

## 6. 性能基准测试方法

### 6.1 测试环境

```
硬件：16 vCPU / 64GB RAM / 1TB SSD
数据：100 万 768 维向量
查询：随机 1000 次，Top-10
索引：HNSW (M=16, efConstruction=200)
```

### 6.2 测试代码

```python
import time
import numpy as np
from qdrant_client import QdrantClient

# 准备数据
vectors = np.random.rand(1_000_000, 768).astype('float32')
queries = np.random.rand(1000, 768).astype('float32')

# 插入性能
client = QdrantClient("localhost")
start = time.time()
client.upload_collection("test", vectors=vectors, ids=list(range(len(vectors))))
print(f"Insert: {time.time() - start:.2f}s")

# 查询性能
latencies = []
for q in queries:
    start = time.time()
    client.search("test", query_vector=q.tolist(), limit=10)
    latencies.append((time.time() - start) * 1000)

print(f"P50: {np.percentile(latencies, 50):.2f}ms")
print(f"P95: {np.percentile(latencies, 95):.2f}ms")
print(f"P99: {np.percentile(latencies, 99):.2f}ms")
print(f"QPS: {1000 / (sum(latencies) / 1000):.0f}")
```

### 6.3 评估指标

- 召回率（Recall@K）：与 Flat 索引对比
- 延迟：P50/P95/P99
- QPS：吞吐量
- 内存占用
- 索引构建时间

## 7. 最佳实践

### 7.1 数据建模

```python
# 推荐 schema
{
    "id": "doc-001",                    # 唯一标识
    "vector": [0.1, 0.2, ...],          # 向量（768/1024/1536 维）
    "payload": {                        # 元数据
        "title": "标题",
        "content": "原文",
        "source": "wiki",
        "tags": ["AI", "ML"],
        "created_at": "2026-06-12"
    }
}
```

### 7.2 索引选择

```
数据量 < 10万  → Flat（100% 召回）
10万-100万     → HNSW（性能 + 召回平衡）
100万-1亿      → IVF_PQ（内存优化）
> 1亿          → DiskANN（磁盘索引）
```

### 7.3 性能调优

- **批量插入**：单次 batch > 1000
- **预热查询**：首次查询会触发索引加载
- **连接池**：避免频繁建连
- **异步 I/O**：提高吞吐

### 7.4 混合检索

```python
# Qdrant 混合检索示例
results = client.search(
    collection_name="docs",
    query_vector=query_emb,
    query_filter=models.Filter(...),       # 元数据过滤
    limit=10,
    search_params=models.SearchParams(
        quantization=models.QuantizationSearchParams(
            rescore=True                   # 重排序
        )
    )
)
```

## 8. 参考资料

1. Johnson, J., Douze, M., Jégou, H. (2019). *Billion-scale similarity search with GPUs*. arXiv.
2. Malkov, Y., Yashunin, D. (2018). *Efficient and robust approximate nearest neighbor search using Hierarchical Navigable Small World graphs*. arXiv.
3. Subramanya, S. et al. (2019). *DiskANN: Fast Accurate Billion-point Nearest Neighbor Search on a Single Node*. NeurIPS.
4. 各产品官方文档：
   - Milvus：<https://milvus.io/docs>
   - Qdrant：<https://qdrant.tech/documentation>
   - Weaviate：<https://weaviate.io/developers/weaviate>
   - Chroma：<https://docs.trychroma.com>

## 索引

### 关键词索引

- **B**: BM25, Batch Insert
- **C**: Cosine Similarity, CUDA
- **D**: DiskANN, Distance Metric
- **E**: Embedding, efConstruction
- **F**: FAISS, Flat Index
- **G**: GPU Acceleration, Graph Index
- **H**: HNSW, Hybrid Search
- **I**: IVF, Index
- **L**: LSH (Locality-Sensitive Hashing)
- **M**: Milvus, Metadata Filter
- **N**: Nearest Neighbor
- **P**: PQ (Product Quantization), Pinecone
- **Q**: QPS, Quantization
- **R**: Recall@K, Rescore
- **S**: ScaNN, Sharding
- **V**: Vector Search, VPS

### 产品官网索引

| 产品 | 官网 |
|------|------|
| Milvus | <https://milvus.io> |
| Qdrant | <https://qdrant.tech> |
| Weaviate | <https://weaviate.io> |
| Chroma | <https://trychroma.com> |
| Pinecone | <https://pinecone.io> |
| pgvector | <https://github.com/pgvector/pgvector> |
| FAISS | <https://github.com/facebookresearch/faiss> |

---

**修订记录**

| 版本 | 日期 | 修订内容 |
|------|------|---------|
| v1.0 | 2026-06-12 | 初版发布 |
