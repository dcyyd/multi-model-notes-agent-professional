# 大语言模型架构综述

**文档编号**：DOC-2026-001
**版本**：v1.0
**发布日期**：2026-06-12
**文档类型**：技术白皮书
**适用读者**：AI 研究员、算法工程师、技术管理者

---

## 目录

1. [概述](#1-概述)
2. [Transformer 基础](#2-transformer-基础)
3. [主流 LLM 架构演进](#3-主流-llm-架构演进)
4. [训练范式](#4-训练范式)
5. [推理优化](#5-推理优化)
6. [多模态扩展](#6-多模态扩展)
7. [评估基准](#7-评估基准)
8. [参考资料](#8-参考资料)

---

## 1. 概述

大语言模型（Large Language Model, LLM）是基于 Transformer 架构、参数量在数十亿至数万亿规模、在大规模文本语料上预训练的语言模型。自 2017 年 Transformer 架构提出以来，LLM 经历了从 GPT-1/2/3 到 GPT-4、Claude、Gemini 等多代演进，已在自然语言处理、代码生成、复杂推理等多个领域取得突破性进展。

本文系统梳理主流 LLM 架构的演进路线、训练方法、推理优化技术及多模态扩展方案，为相关研究人员提供参考。

## 2. Transformer 基础

### 2.1 核心组件

Transformer 由以下核心组件构成：

**自注意力机制（Self-Attention）**：

```
Attention(Q, K, V) = softmax(QK^T / √d_k) V
```

其中：
- `Q` (Query)：查询向量
- `K` (Key)：键向量
- `V` (Value)：值向量
- `d_k`：键向量维度（缩放因子）

**多头注意力（Multi-Head Attention）**：

```
MultiHead(Q, K, V) = Concat(head_1, ..., head_h) W^O
其中 head_i = Attention(QW_i^Q, KW_i^K, VW_i^V)
```

### 2.2 位置编码

由于 Self-Attention 是置换不变（permutation-invariant）的，需要额外注入位置信息：

| 方法 | 公式 | 特点 |
|------|------|------|
| 绝对位置编码 | `PE(pos, 2i) = sin(pos/10000^(2i/d))` | 简单，外推性差 |
| 相对位置编码 | 在注意力分数上加相对位置偏置 | T5、DeBERTa 采用 |
| RoPE | 旋转位置编码 | LLaMA、ChatGLM 采用 |
| ALiBi | 线性偏置注意力 | 优秀外推性 |

## 3. 主流 LLM 架构演进

### 3.1 架构对比

| 模型 | 发布时间 | 参数量 | 架构特点 | 训练数据 |
|------|---------|--------|---------|---------|
| GPT-3 | 2020-05 | 175B | Decoder-only | 570GB |
| LLaMA-1 | 2023-02 | 7B-65B | Decoder + RoPE + SwiGLU | 1.4T tokens |
| LLaMA-2 | 2023-07 | 7B-70B | + GQA + RLHF | 2T tokens |
| Qwen-2 | 2024-06 | 0.5B-72B | + 多语言优化 | 12T tokens |
| DeepSeek-V2 | 2024-05 | 236B (MoE) | MoE + MLA | 8.1T tokens |
| LLaMA-3 | 2024-04 | 8B-405B | + 128K 上下文 | 15.6T tokens |

### 3.2 Decoder-Only 成为主流

当前主流 LLM 几乎全部采用 Decoder-Only 架构，原因：

1. **统一的自回归生成范式**：适合生成任务
2. **In-context Learning 能力**：few-shot 表现优异
3. **规模效应显著**：参数量越大，能力越强
4. **可扩展到多模态**：只需加 encoder 即可

### 3.3 MoE 架构

Mixture of Experts（混合专家）通过稀疏激活实现"大参数、低计算"。

```
输入 x → Router → 选择 Top-K 专家 → 聚合输出
```

**代表模型**：
- Mixtral 8x7B（Mistral）
- DeepSeek-V2（236B 总参数，21B 激活）
- Grok-1（314B 总参数，86B 激活）

**优势**：
- 训练时每个 token 只激活部分专家 → 训练成本可控
- 推理时同样稀疏激活 → FLOPs 降低
- 专家专业化 → 不同专家处理不同领域

## 4. 训练范式

### 4.1 三阶段训练

```
① 预训练 (Pre-training)        → 学习通用知识
    ↓
② 监督微调 (SFT)              → 学习指令遵循
    ↓
③ 人类反馈强化学习 (RLHF/DPO)   → 对齐人类偏好
```

### 4.2 预训练关键技术

- **数据配比**：高质量网页 + 书籍 + 代码 + 多语言
- **分词器 (Tokenizer)**：BPE、SentencePiece、Unigram
- **学习率调度**：Warmup + Cosine Decay
- **混合精度训练**：FP16/BF16 + FP32 Master
- **梯度累积**：模拟大 batch
- **ZeRO 优化器**：DeepSpeed 显存优化
- **Flash Attention**：高效注意力实现

### 4.3 RLHF vs DPO

| 维度 | RLHF | DPO |
|------|------|-----|
| 训练稳定性 | 较差 | 较好 |
| 资源需求 | 高（需训练奖励模型 + PPO） | 低（直接优化） |
| 效果 | 当前 SOTA | 接近 RLHF |
| 复杂度 | 高 | 低 |
| 代表 | GPT-4, Claude | LLaMA-3-8B-Instruct |

**DPO 核心思想**：跳过奖励模型，直接用偏好数据优化策略。

```python
# DPO Loss 简化版
def dpo_loss(policy_chosen_logps, policy_rejected_logps, 
             ref_chosen_logps, ref_rejected_logps, beta=0.1):
    policy_logratios = policy_chosen_logps - policy_rejected_logps
    ref_logratios = ref_chosen_logps - ref_rejected_logps
    logits = beta * (policy_logratios - ref_logratios)
    loss = -F.logsigmoid(logits).mean()
    return loss
```

## 5. 推理优化

### 5.1 KV Cache

自回归生成时缓存历史 K/V，避免重复计算。

**显存占用**：
```
KV Cache = 2 × num_layers × num_heads × seq_len × head_dim × batch_size × bytes_per_param
```

例：LLaMA-7B，2048 上下文，FP16，约 1GB。

### 5.2 量化（Quantization）

| 精度 | 显存节省 | 质量损失 | 适用场景 |
|------|---------|---------|---------|
| FP32 | 0% | 无 | 训练 |
| FP16/BF16 | 50% | 极小 | 训练/推理 |
| INT8 | 75% | 轻微 | 推理 |
| INT4 (GPTQ/AWQ) | 87.5% | 较小 | 边缘部署 |
| INT2 (BitNet) | 93.75% | 实验性 | 研究 |

### 5.3 推测解码（Speculative Decoding）

用小模型（draft）生成候选 token，大模型（target）批量验证。

**加速比**：2-3x（不损失质量）

### 5.4 服务框架

- **vLLM**：PagedAttention，连续批处理
- **TGI**（Text Generation Inference）：Hugging Face
- **TensorRT-LLM**：NVIDIA 优化
- **SGLang**：结构化生成
- **LMDeploy**：企业级部署

## 6. 多模态扩展

### 6.1 架构分类

| 类型 | 代表 | 架构 |
|------|------|------|
| 视觉-语言 | GPT-4V, Qwen-VL | ViT 编码 + LLM 解码 |
| 语音-语言 | Whisper + LLM | ASR + 文本推理 |
| 视频-语言 | Video-LLaVA, Gemini-1.5 | 时空编码 + LLM |
| 任意模态 | GPT-4o, Gemini-1.5 | 统一 Tokenization |

### 6.2 视觉-语言模型

```
┌─────────┐     ┌──────────┐     ┌──────────┐
│ Image   │ ─→  │ ViT      │ ─→  │ LLM      │ ─→ Output
│ Input   │     │ Encoder  │     │ Decoder  │
└─────────┘     └──────────┘     └──────────┘
                       ↓
               Projector (MLP/Q-Former)
```

**代表项目**：
- LLaVA：简单 MLP projector
- Qwen-VL：Q-Former + 视觉专家
- InternVL：动态分辨率

## 7. 评估基准

### 7.1 通用能力

| 基准 | 评估内容 |
|------|---------|
| MMLU | 57 个学科的多选题 |
| HellaSwag | 常识推理 |
| ARC-Challenge | 小学科学推理 |
| GSM8K | 小学数学 |
| HumanEval/MBPP | 代码生成 |

### 7.2 中文能力

| 基准 | 评估内容 |
|------|---------|
| C-Eval | 中文综合学科 |
| CMMLU | 中文多任务 |
| MMCU | 中文多模态 |

### 7.3 长上下文

| 基准 | 上下文长度 |
|------|----------|
| RULER | 4K-128K |
| LongBench | 多任务长文本 |
| Needle-in-a-Haystack | 关键信息检索 |

## 8. 参考资料

1. Vaswani et al. (2017). *Attention Is All You Need*. NeurIPS.
2. Brown et al. (2020). *Language Models are Few-Shot Learners*. NeurIPS.
3. Touvron et al. (2023). *LLaMA: Open and Efficient Foundation Language Models*. arXiv.
4. Ouyang et al. (2022). *Training Language Models to Follow Instructions with Human Feedback* (RLHF). NeurIPS.
5. Rafailov et al. (2023). *Direct Preference Optimization: Your Language Model is Secretly a Reward Model*. NeurIPS.
6. DeepSeek-AI (2024). *DeepSeek-V2: A Strong, Economical, and Efficient Mixture-of-Experts Language Model*. arXiv.
7. Anthropic. (2024). *Claude's Constitution*. Anthropic Blog.

## 索引

### 7.1 关键词索引

- **A**: Attention, Alibi, AWQ
- **B**: BPE, BF16, BitNet
- **C**: Cross-Entropy, Cosine Schedule
- **D**: DPO, DeepSpeed
- **E**: Embedding, Expert (MoE)
- **F**: FP16, Flash Attention
- **G**: GQA, GPTQ
- **H**: HumanEval, Hugging Face
- **I**: INT8, INT4
- **K**: KV Cache
- **L**: LLaMA, LLM, LoRA
- **M**: MMLU, MoE, MTP
- **P**: PPO, PagedAttention
- **Q**: Q-Former, Quantization
- **R**: RoPE, RLHF, RULER
- **S**: SFT, Speculative Decoding, SwiGLU
- **T**: Tokenizer, TGI
- **V**: vLLM, ViT
- **Z**: ZeRO

### 7.2 模型索引

| 名称 | 厂商 | 链接 |
|------|------|------|
| GPT-4 | OpenAI | <https://openai.com> |
| Claude 3.5 | Anthropic | <https://anthropic.com> |
| Gemini 1.5 | Google | <https://deepmind.google> |
| LLaMA 3 | Meta | <https://llama.meta.com> |
| Qwen 2 | 阿里 | <https://qwen.alibaba.com> |
| DeepSeek V2 | 深度求索 | <https://deepseek.com> |
| 智谱 GLM-4 | 智谱 AI | <https://zhipuai.cn> |

---

**版权声明**：本文档为内部学习资料，仅供研究使用。

**修订记录**：

| 版本 | 日期 | 修订内容 |
|------|------|---------|
| v1.0 | 2026-06-12 | 初版发布 |
