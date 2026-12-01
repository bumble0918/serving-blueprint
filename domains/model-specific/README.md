# 模型架构知识

从 checkpoint 确定模型实际执行的组件，逐层记录权重、张量形状和跨步状态。生成服务时，将这份记录交给 [PyPTO 执行设计](../pypto-serving-design/README.md)，据此编译入口、分配状态并构造 ModelRunner 的参数。

## 按组件阅读

| 组件 | 核对内容 | 文档 |
| --- | --- | --- |
| Embedding | 词表、权重共享、条件查表和历史 | [Token Embedding](embedding/token-embedding.md)、[Engram](embedding/engram.md) |
| Attention | 每层的历史可见集合、状态表示和读写位置 | [Full Attention](attention/full-attention.md)、[MLA](attention/mla.md)、[Sparse Attention](attention/sparse-attention.md)、[Linear Attention](attention/linear-attention.md) |
| 混合状态 | 逐层组合、缓存组、共同可恢复边界 | [Hybrid Attention](attention/hybrid-attention.md)、[Hybrid KV Cache](attention/hybrid-kv-cache.md) |
| FFN | 投影形状、专家路由、分片和归并 | [Dense FFN](ffn/dense-ffn.md)、[MoE](ffn/moe.md) |
| Draft | 目标模型接口、验证行、接受后提交 | [Draft 总览](draft/README.md)、[MTP](draft/mtp.md)、[DSpark](draft/dspark.md) |

## 从 checkpoint 推导组件

1. 读取 `model_type`、`architectures` 和实际文本配置。核对权重索引、tokenizer 与特定变体，区分主干、采样头和 draft 权重。
2. 用 `layer_types`、每层压缩或窗口配置、专家数量与路由规则、`engram_layer_ids` 等逐层整理组件。配置缺项时，对照权重名、形状和模型前向，标记待确认项。
3. 分开记录 attention 的可见范围、状态表示和位置编码。Full/Sparse 描述可见范围，MLA 描述 Q/K/V 的表示，GDN/KDA 描述递推状态。逐层生成状态清单，包括共享 KV 的生产层与读取层。
4. 从 `speculative` 配置和 draft 权重确认草拟方法、候选数和验证接口。单独核对部署 runtime、拓扑和编译入口覆盖的能力。

## 模型组合示例

| 模型或接入变体 | 主干结构 | 要核对的状态和执行路径 |
| --- | --- | --- |
| Qwen3-14B | Token Embedding、全量 GQA、Dense FFN | 按层存储 K/V，核对 Q 头到 KV 头映射。PyPTO 的该接入可作为基础执行案例 |
| Qwen3.5 文本模型 | 全量 attention 与 GDN 按层组合，FFN 随 dense / MoE 变体选择 | 分别记录 full KV、卷积历史与递推状态。vLLM 展示按 `layer_types` 选择层以及独立的 MTP 接入 |
| GLM-5.3-Flash | 稀疏 MLA 与 KDA 按层组合 | PyPTO 的该路径同时管理 attention 页和 KDA checkpoint。核对索引状态、每组保留范围和安全续接位置 |
| DeepSeek V2/V3 与 V3.2 | V2/V3 的 MLA 路径，V3.2 的索引稀疏路径，按层选择 Dense FFN 或 MoE | vLLM 可用于对照 latent、位置分量、索引候选和各层专家路由 |
| DeepSeek V4 | SWA 与压缩历史分支按层组合，含 MoE | PyPTO 的 MTP 和 DSpark 分别接入。核对滚动窗口、压缩历史、索引和压缩器状态 |
| DeepSeek V4.1 | 含 Engram 的变体、窗口与压缩历史组、MoE | 先查实际 Engram 层、KV 生产层和复用层，再核对 draft 配置。PyPTO 的组合执行路径包含 DSpark 接入 |

## 向执行 ABI 交接

| 表 | 至少记录的字段 |
| --- | --- |
| 逐层组件 | 层号、组件类型、参与分支、输入输出形状、权重来源及布局 |
| 每请求状态 | 所属层和生产者、每 token 或 checkpoint 的状态形状与 dtype、逻辑位置、保留范围、读写和提交边界 |
| Draft | 目标与 draft 的交接张量、共享权重、验证位置、接受长度、回滚和清理规则 |

用相同输入核对一次完整前向和分块续接。混合模型加测分组前缀恢复，投机模型加测拒绝后的一步普通 decode。通用请求和缓存生命周期见 [Serving System Design](../serving-system-design/README.md)。
