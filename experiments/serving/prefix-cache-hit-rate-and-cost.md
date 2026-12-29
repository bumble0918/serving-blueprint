# Prefix Cache 命中率和实际收益

## 触发条件

服务已经暴露 Prefix Cache 命中信息，需要判断缓存是否减少了真实 Prefill 工作，或者命中率较高但 TTFT 仍然偏高时，进入本案例。

## 指标口径

需要分别记录请求级和服务进程级指标。

- `cached_tokens` 表示当前请求实际跳过的 prompt token。
- `request_hit_rate` 表示当前请求的 `cached_tokens / prompt_tokens`。
- `queries_tokens` 表示参与 Prefix Cache 查找的 prompt token 总数。
- `hits_tokens` 表示实际复用的前缀 token 总数。
- `process_hit_rate` 表示 `hits_tokens / queries_tokens`，边界是服务进程生命周期。
- `prefill_tokens_computed` 表示实际计算的输入 token，需要与命中 token 一起核对。

指标单位和重启边界必须写入 metrics 合同。缓存重启后清空时，累计命中率也需要重新建立基线。

## 对照步骤

1. 记录模型、tokenizer、模板、运行配置、KV 页大小和命名空间。
2. 用冷请求建立一个已完成并可复用的前缀。
3. 用相同 token 前缀发送热请求，检查 `cached_tokens` 和服务端 cache hit 事件。
4. 用相同 token 前缀和不同后缀发送部分命中请求。
5. 使用不同 `X-PyPTO-Cache-Namespace` 发送隔离请求。
6. 对比缓存开启、关闭和服务重启后的 Prefill 工作量、TTFT 和状态资源。
7. 检查请求完成、取消、淘汰和并发交错后的引用计数与空闲页。

理论相同的文本不能替代服务端实际命中证据。消息模板、特殊 token、tokenizer 版本、位置配置和命名空间都可能改变 key。

## 收益归因

命中率上升但 TTFT 没有下降时，按以下边界拆分时间。

```text
请求排队
  → Prefix Cache 查找
  → snapshot restore 或状态复制
  → 剩余 Prefill
  → 首 token 设备执行
  → 输出发布
```

命中 token 只能说明重复输入被识别。它不能单独证明 snapshot restore、GDN 或卷积状态复制、KV 引用保留和调度等待已经低于被省掉的 Prefill 成本。

## 安全和容量

Prefix key 应包含模型、tokenizer、影响前向的配置和允许共享的安全域。需要租户隔离时，将命名空间纳入 key。公共 metrics 只暴露 token 数、命中率、条目数、页数和淘汰计数，不暴露原始 prompt 或用户信息。

缓存容量验证需要按每 rank 分解权重、KV 页、snapshot、递推状态、workspace 和编译运行时占用。缓存条目数增加不代表设备一定能承载更多并发请求。

## 接受条件

- 冷请求命中为零，热请求命中 token 与服务端事件一致。
- 不同命名空间不会复用同一条前缀。
- 部分命中和完整命中都能正确继续 decode。
- 开启和关闭缓存的输出 token、stop、usage 和状态结果一致。
- 取消、淘汰和服务停止后没有共享页或状态槽泄漏。
- TTFT、Prefill 计算量和 restore 成本均有可复算证据。
