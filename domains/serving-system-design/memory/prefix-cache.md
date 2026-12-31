# Prefix Cache

## 前缀复用的原理

多个请求可能拥有相同的输入前缀。由于前缀的模型状态只由前缀 token 和相关执行配置决定，可以把已经计算过的状态复用给后续请求，减少重复 prefill。

复用的关键不是“文本相同”，而是以下输入在语义上全部相同：

- token 序列和边界
- tokenizer 和特殊 token 规则
- 模型和权重身份
- 影响前向的执行配置
- cache 数据类型和布局
- 位置编码或上下文偏置规则
- 租户和安全隔离范围

因此 prefix key 必须是这些条件的规范化摘要，不能只使用原始字符串哈希。

## 缓存结构

前缀 cache 通常需要把序列前缀组织成可查找的树或哈希索引结构。每个节点或条目代表一段连续 token 和对应的已提交状态。

```text
root
 ├── prefix A ── prefix A1
 └── prefix B ── prefix B1
```

在长上下文（如 64K–256K）和多轮对话场景下，直接以完整 token 序列作为键并做线性前缀比对会带来显著的 Host 内存占用和 $O(N \cdot L)$ 查找开销。更可扩展的做法是采用**链式块哈希 + 尾部 token 索引**：

- 以物理 KV 块大小（`block_size`）为单位，计算链式摘要 `h_0 = root_hash`，`h_i = hash(h_{i-1} || block_i)`；
- 每个缓存条目的键为 `(block_hash, tail_tokens)`，其中 `block_hash` 是前缀中所有完整块的链式摘要，`tail_tokens` 仅保存末尾不足一整块的 `0 .. block_size - 1` 个 token；
- 辅以 `block_hash -> {tail_tokens: entry}` 的二级哈希表，查询时对输入 prompt 计算一次链式块哈希，再从最长可能块下标**自顶向下**做 $O(1)$ 探测，首次命中的最长严格前缀（`entry.length < len(prompt)`）即为最优复用点。

这种索引同时支持**块对齐稀疏检查点**和**非块对齐的精确轮次边界**。查询时找到最长的可复用前缀，且命中长度不能超过已提交和已封存的 cache 范围。

```python
def lookup_prefix(token_ids, block_size, by_block_hash):
    max_blocks = (len(token_ids) - 1) // block_size
    hashes = compute_chained_block_hashes(token_ids, block_size, max_blocks=max_blocks)
    for b in range(max_blocks, -1, -1):
        bucket = by_block_hash.get(hashes[b])
        if not bucket:
            continue
        base = b * block_size
        best = None
        for tail_tokens, entry in bucket.items():
            if entry.length < len(token_ids) and tuple(token_ids[base:entry.length]) == tail_tokens:
                if best is None or entry.length > best.length:
                    best = entry
        if best is not None:
            return best
    return None
```

## 命中后的请求状态

命中前缀后，请求不能简单地从队列中删除。它需要获得一个新的 cache reservation，并记录：

- 共享前缀的引用
- 已有逻辑长度（及 `cached_prompt_tokens`）
- 尚未计算的输入 token 范围
- 后续生成的私有追加范围
- 与共享 block 关联的释放责任

当命中点落在**非块对齐位置**（`matched % block_size != 0`）且末尾共享页引用计数大于 1 时，追加新 token 前必须对该共享页执行**设备端写时复制（Copy-on-Write）**，再更新页表并释放旧页引用，确保其他请求或缓存条目看到的共享页不可变。

命中后仍有输入 token 时，请求进入剩余 prefill。完全命中时（或保留最后 1 个 token 触发首步 logits/sampler 时），必须确认 sampler、位置状态以及投机解码（如 MTP）所需的尾部隐状态已经正确恢复。

## 写入、封存与混合状态快照策略

只有执行成功并且状态完整的范围才能进入 prefix index。执行中的 block、部分失败的 block 和含有请求私有信息的范围不能直接封存。

对于纯全注意力模型，已提交的 KV 页可在任意完整块边界切分复用；但对于**混合架构模型**（如线性注意力 / Gated DeltaNet / Mamba + 全注意力，或带投机解码尾部隐状态的模型），复用某一前缀边界必须同时保存该边界精确对应的循环/卷积状态（`recurrent` / `conv`）以及必要的尾部 `hidden` 状态，不能任意截断。

在这种架构下，快照写入时机直接决定吞吐、TTFT 和命中率：

1. **避免逐 Prefill 分块无条件写快照（反例）**：在长上下文分块 Prefill（如每 2,048 token 一块）中，若每个中间块都执行一次全量状态 D2H 拷贝并写入缓存，不仅会引入大量同步拷贝开销（单次长 Prefill 可能产生数 GiB 冗余 D2H 流量），还会迅速冲刷有限的缓存槽位，在并发多轮会话的下一轮到达前就将其早期快照淘汰，同时让大部分 HBM KV 池处于闲置状态。
2. **分层快照策略（推荐）**：
   - **高优先级边界（`priority=1`）**：在**Prompt Prefill 完成点**以及**Decode 正常结束的轮次边界**写入快照。其中 Decode 结束点应使用执行线程独占维护的 `committed_tokens`（严格等于已提交到 KV 与循环状态的 `pages.length`），避免在异步调度（`async_scheduling`）或投机验证多 token 接收场景下与调度线程的 `generated` 列表发生竞态。
   - **低优先级稀疏检查点（`priority=0`）**：在超长 Prefill 过程中仅按较大的块对齐步长（如每 16,384 token，可配置）写入稀疏检查点，既能在跨会话共享长前缀分叉时获得深度命中，又将中间快照的 D2H 流量降低一个数量级。
3. **去重与零额外拷贝**：在发起设备到主机状态拷贝前，先按索引键检查是否已命中现有条目（`touch_prefix` 仅刷新 LRU 并可提升优先级，直接跳过 D2H）；当调用方新分配并移交主机快照缓冲所有权时，入库无需再次执行 `.clone()` 内存拷贝。

```python
def maybe_publish_prefix(slot, committed_tokens, pages, priority):
    if pages.released or len(committed_tokens) != pages.length:
        return
    if prefix_index.touch_prefix(committed_tokens, priority=priority):
        return  # 已缓存，直接跳过设备状态 D2H 拷贝
    state_snapshot = copy_device_state_to_host(slot)
    prefix_index.store(
        token_ids=committed_tokens,
        pages=retain_shared_blocks(pages),
        state=state_snapshot,
        priority=priority,
        copy=False,
    )
```

## 淘汰和引用

prefix cache 同时受条目上限（Host 快照内存预算）和物理 KV 池容量约束。条目上限不应过小（例如与并发数相当的极小上限极易引发抖动），应允许缓存容量大到由 HBM KV 池利用率自然主导多轮会话的驻留集合。

淘汰建议采用**优先级与空间回收感知的 LRU 策略**：

- **达到条目上限时**：优先淘汰最旧的低优先级条目（`priority=0` 的中间稀疏检查点），保护高优先级的 Prompt 完成点与轮次结束点（`priority=1`）；仅当不存在低优先级条目时再按 LRU 淘汰最旧的高优先级条目。
- **物理 KV 页不足触发驱逐时**：优先淘汰最旧且能**立即释放至少一个物理 KV 页**（存在 `ref_cnt == 1` 的页）的条目（同样先考虑 `priority=0`，再考虑 `priority=1`），避免先淘汰被其他活动请求或更长前缀完全共享的条目而白白丢失索引却未腾出空间；若所有条目均共享页，则回退到按 LRU 逐个驱逐直至页链引用归零。

淘汰只删除索引引用（同时清理主 LRU 表与二级 `block_hash` 索引，避免悬挂引用）。物理 block 只有在以下引用都消失后才能回收：

- prefix index
- 使用该前缀的活动请求
- 运行中的执行计划
- 正在进行的迁移或传输

## 与生成配置的关系

温度和 top-p 通常只影响采样，不影响前缀状态，因此可以共享同一前向 cache。某些会改变模型输入或位置状态的选项则必须进入 key。

任何配置是否进入 key，都应根据“它是否可能改变被复用状态”判断，而不是根据参数名字判断。无法证明兼容时，应放弃命中并重新计算。

## 命中率和成本口径

请求级 `cached_tokens / prompt_tokens` 表示当前请求跳过的输入工作。服务进程级命中率应使用参与查找的 prompt token 和实际复用的前缀 token 作为分子分母，并明确重启、模型版本和命名空间边界。缓存条目命中次数不能替代 token 级命中率。

命中率需要与 `prefill_tokens_computed`、snapshot restore、状态复制、KV 页引用和首 token 延迟一起观察。命中只证明索引找到了兼容前缀，不能单独证明恢复成本小于重复 Prefill 成本。[Prefix Cache 命中率和实际收益](../../../experiments/serving/prefix-cache-hit-rate-and-cost.md)

## 安全和隔离

前缀缓存可能使不同请求共享物理状态。服务必须明确允许的共享边界。需要隔离时，把租户、权限、模型版本或安全域纳入 key，或者完全关闭跨边界复用。

不能把完整输入、用户信息或原始文本保存在公共索引的可观测字段中。诊断只记录命中长度、配置摘要和统计信息。

## 可观测性与指标对齐

仅统计请求粒度的 `hits` / `misses` 无法准确反映长短不一或多轮负载下的真实 Prefill 计算节省，也无法与主流推理引擎（如 vLLM）直接对齐比较。前缀缓存应同时提供 **token 级计数器**和标准 API 字段：

- **服务端内部与 Prometheus 指标**：
  - `prefix_cache_queries_tokens`（对齐 `vllm:prefix_cache_queries_total`）：累计参与前缀查询的 prompt token 总数。对于因显存压力被抢占（preemption）后重新准入的请求，应避免重复累加查询计数（`record_metrics=False`）。
  - `prefix_cache_hits_tokens`（对齐 `vllm:prefix_cache_hits_total`）：累计实际复用的前缀 token 总数。
  - `prefix_cache_hit_rate = hits_tokens / queries_tokens`，并配合请求级 `hits`/`misses`、`evictions`、`cached_prefixes`、`max_prefix_entries` 以及 `kv_cache_usage_perc` 一起诊断容量瓶颈或槽位抖动。
- **OpenAI 兼容 `usage` 字段**：在流式（`stream_options.include_usage=true`）与非流式响应中统一返回 `usage.prompt_tokens_details.cached_tokens`，便于压测工具（如 AIPerf）与客户端直接核对端到端缓存读取比例，且不改变 `prompt_tokens` 的对外语义。

## 验证方法

- 首次请求和相同前缀的后续请求输出一致（覆盖非块对齐精确边界、稀疏中间检查点命中以及 Decode 轮次结束点命中）。
- 相同文本但不同 tokenizer、模型版本或位置配置不会错误命中。
- 部分命中、完全命中和无命中都能正确进入后续状态（含投机解码 / MTP 尾部隐状态与草稿 KV 一致性）。
- 共享前缀被多个请求使用时，任何一个请求的追加（含非块对齐尾页 COW）都不会修改共享页。
- 多并发交错长 Prefill 与多轮续写下，早期会话不会被自身或其他会话的中间分块冲刷出缓存；低优先级稀疏检查点优先于轮次边界被淘汰，且 HBM 压力驱逐能正确回收物理页、无 use-after-free 或引用泄漏。
- cache 命中只减少重复计算，不改变对外 `prompt_tokens` 和延迟字段的定义，且 `/metrics`、Prometheus 暴露与 `usage.prompt_tokens_details.cached_tokens` 之间的 token 计数完全一致（抢占重算不重复计入）。
