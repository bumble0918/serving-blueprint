# Serving 插桩合同

## 第一性原理

性能 trace 必须把请求从进入服务到完成交付的等待和执行拆开。一个持续生成请求至少经历：

~~~text
request
  → tokenize / validate
  → queue / admission
  → schedule
  → worker prepare
  → bind / submit
  → wait / reclaim
  → sample / detokenize
  → stream / retire
~~~

每个阶段需要稳定的开始和结束边界。只记录 metrics、HTTP 状态码或最终延迟无法说明时间消耗发生在哪个阶段。

## Profile level

| level | 必须覆盖 | 用途 |
| --- | --- | --- |
| e2e | request、queue、scheduler、first token、output、finish | 端到端请求和用户可见延迟 |
| kernel | Worker、ModelRunner、bind、submit、wait、reclaim、runtime wrapper | serving 到 runtime 的职责分解 |
| verbose | cache、chunk、sampling、detokenize、状态和调试事件 | 精细诊断，采集开销更高 |

更高 level 只能开启已实现的事件。它不会自动生成缺少插桩的模型执行 span。正常服务路径的默认 level 应关闭或只保留任务规定的最低级别。

## 事件命名

| 类别 | 推荐事件 | 起止边界 |
| --- | --- | --- |
| request | request.accept、request.tokenize、request.finish | 服务接收、输入准备和终止 |
| scheduler | scheduler.queue、scheduler.schedule、scheduler.commit | 等待、计划生成和结果提交 |
| worker | worker.prepare、worker.bind、worker.run、worker.reclaim | Worker 侧准备、调用和结果回收 |
| runtime | runtime.submit、runtime.wait、runtime.release | runtime 接口的实际调用边界 |
| state | state.allocate、state.prefix_hit、state.reclaim | cache、slot 和状态所有权 |
| sampling | sampling.sample、sampling.detokenize | token 选择和增量文本转换 |
| output | output.first_token、output.sse_send、output.finish | 服务端交付边界 |
| profile | profile.start、profile.stop、profile.flush | profile session 控制 |

每个 duration event 使用 Chrome trace event 结构：

~~~json
{
  "name": "worker.decode",
  "cat": "worker",
  "ph": "X",
  "ts": 1234567890,
  "dur": 240,
  "pid": 1001,
  "tid": 1002,
  "args": {
    "batch_id": "batch-7",
    "step_id": 12,
    "phase": "decode",
    "actual_b": 4,
    "valid_rows": 4
  }
}
~~~

ts 和 dur 使用 host monotonic microseconds。pid、tid 保留真实进程和线程身份。事件必须有稳定的 name、cat、ph、ts、dur、pid 和 tid。

## 关联字段

按事件适用范围添加以下字段：

- request_id
- batch_id
- step_id
- invocation_id
- rank
- device
- phase
- actual_b
- valid_rows
- position_start
- position_end
- slot
- generation
- prefill_chunk
- prefix_hit_tokens
- draft_count
- accepted_count

高频 trace 可以只在父 span 携带共享字段，子 span 携带变化字段。请求 ID 可以出现在 trace args 中，但不应作为 metrics label。

## 插桩位置

~~~python
with profile_span(
    "worker.decode",
    cat="worker",
    level="kernel",
    args={
        "batch_id": batch_id,
        "step_id": step_id,
        "phase": "decode",
        "actual_b": actual_b,
        "valid_rows": valid_rows,
    },
):
    result = execute_decode(batch)
~~~

异步执行时，prepare、submit、wait 和 reclaim 分开记录。runtime.wait 的时长可能包含设备执行和等待，事件名称与类别不能伪装成纯 device compute。

请求 span 必须覆盖完整流式生命周期。至少区分首个 token 已生成、服务端开始 SSE 写入、服务端完成 SSE 写入、客户端收到数据、请求终止和资源回收。

## 插桩不变量

- 同一事件不能同时属于两个 request generation。
- 同一 invocation_id 只能对应一个实际 runtime 调用。
- mixed batch 能从 batch 到 request 和执行行恢复映射。
- draft、verify、restore 分开记录。
- profile 关闭时，业务行为和正式性能路径不改变。
- profile 写入失败不能覆盖原始请求异常。
