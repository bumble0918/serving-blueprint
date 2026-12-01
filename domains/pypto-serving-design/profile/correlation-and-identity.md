# Trace 关联与身份

## 关联链

端到端分析需要把 serving 侧和 native Host trace 连接起来：

~~~text
request_id
  → batch_id
  → step_id
  → invocation_id
  → rank / device
  → native PID / TID
  → Simpler Host STRACE span
~~~

| 身份 | 作用 |
| --- | --- |
| request_id | 追踪一个客户端请求和流式输出 |
| batch_id | 追踪一次调度产生的执行 batch |
| step_id | 追踪异步 pipeline 中的逻辑 step 顺序 |
| invocation_id | 追踪一次 runtime 或 Worker 调用 |
| rank / device | 追踪分布式执行位置 |
| generation | 防止旧请求状态写入复用 slot |
| slot | 追踪输入、输出和模型状态缓冲所有权 |

## 混合 Batch

mixed batch 不能只记录 batch 大小。每个 batch 需要能恢复：

~~~json
{
  "batch_id": "batch-7",
  "phase": ["prefill", "decode"],
  "request_ids": ["req-a", "req-b"],
  "row_to_request": ["req-a", "req-a", "req-b"],
  "position_start": [16, 17, 24],
  "valid_rows": 3
}
~~~

对每个请求记录所属执行行或行区间、prefill / decode 阶段、chunk 起止位置、cache partition、prefix hit 长度、有效 token 数、输出行和 sampling 行。

padding 行、无效行和编译宽度不能被当成真实请求工作。

## 异步和投机

异步 step 的完成顺序不能替代逻辑身份。每个事件同时带 step_id 和 generation。旧 step 迟到时，分析工具可以把它识别为 stale result，不能把它归因到当前 slot。

投机路径拆分：

~~~text
draft invocation
  → target verify invocation
  → accepted output
  → restore or rollback
  → next anchor
~~~

至少记录 draft 数、验证行数、接受数、拒绝位置和最终提交长度。MTP 的 proposal rounds 属于一次 draft invocation 时，不要把内部 round 数当成多个 decode step。

## 上下文传播

同一进程中的 async task、thread pool 和 callback 需要显式传播 profile context。进程间通过 IPC command 或 Worker 注册信息传递字段。

~~~python
context = {
    "request_id": request_id,
    "batch_id": batch_id,
    "step_id": step_id,
    "generation": generation,
}

with profile_context_scope(context):
    prepare()
    submit()
    reclaim()
~~~

每个 rank 的 native Host trace 通过 PID/TID、进程名、rank map、运行窗口和 host monotonic 时间关联。仅凭时间最近不能证明 invocation 对应关系。

## Manifest

profile manifest 至少保存 workload identity、model、weight、source 和 runtime identity、profile level、start / stop window、host clock domain 和单位、expected ranks、rank-to-device map、serving trace path、native log paths、Simpler converted trace paths、invocation identity evidence、lost counters 和 capture status。
