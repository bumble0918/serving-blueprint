# TP4 并发、编译 batch 和容量边界

## 触发条件

客户端 concurrency 提高后出现排队、429、KV capacity、设备超时或算子执行失败，或者希望把服务并发从当前上限提高到更大值时，进入本案例。

## 并发概念

以下数量需要独立记录。

| 数量 | 含义 |
| --- | --- |
| client concurrency | 客户端同时保持的 HTTP 请求数 |
| max queued requests | 服务等待队列容量 |
| max num seqs | scheduler 允许的活动请求数 |
| execution batch | 单个 DP 副本实际提交给模型的请求数 |
| compiled batch capacity | 算子和 runner 支持的最大请求行数 |
| effective rows | 本轮真正有工作的请求行数 |
| KV admission budget | 由 prompt、输出上限和页大小决定的状态预算 |

HTTP concurrency 为 32 时，如果 `max_num_seqs`、compiled batch 或 KV admission 仍为 8，新增请求只会排队或被拒绝。修改单个 CLI 参数不能证明服务已经支持 32 个活动请求。

## 检查顺序

1. 读取 runner、scheduler、算子入口和启动脚本的 batch 上限。
2. 分别测试 execution batch `1`、`4`、`8`、`16`、`32`，记录实际有效行和 padding 行。
3. 在固定 prompt、output 和 streaming 条件下逐档增加客户端 concurrency。
4. 记录 active、queued、完成、拒绝、超时、取消和 KV capacity 计数。
5. 按 rank 记录权重、KV、GDN 或卷积状态、workspace 和 runtime 峰值。
6. 验证槽位复用、变长请求、EOS、取消、Prefix Cache 和失败恢复。

## 算子和状态约束

并发扩展至少需要同时检查：

- attention、GDN、卷积和采样入口是否支持目标 batch 行数。
- 每个 rank 的输入、状态和通信 buffer 是否按目标行数分配。
- padding 行是否会改变 logits、状态更新或输出顺序。
- device scratch、dependency、task slot 和 runtime heap 是否有足够余量。
- Prefix snapshot 和活动请求是否共享了可写状态。
- prefill token budget 和 decode 行是否在混合批中公平调度。

算子编译通过只能证明某个入口可以装载。需要通过完整 HTTP 请求、状态续接和资源回收证明目标并发。

## 结果记录

每档至少保存以下字段。

```text
client_concurrency
active_peak
queued_peak
effective_batch_p50/p95
prompt_tokens
output_tokens
success/error/cancelled
queue_full/queue_timeout/kv_capacity/device_timeout
per_rank_hbm_peak
ttft_p50/p95
tpot_p50/p95
```

容量提升只有在错误、取消、输出一致性和资源释放都通过时才可以接受。出现设备超时或共享状态错误时，先回退到最后一个通过档位，并保存失败产物。
