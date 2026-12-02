# Asynchronous Scheduling

## 异步化要解决什么问题

同步调度在等待模型执行、通信或输出发送时，无法准备下一步工作。异步调度将控制面和数据面重叠，使 scheduler 可以在当前 batch 执行期间准备后续计划。

异步化只改变等待和并发方式。请求状态、资源所有权和提交顺序仍然需要可证明。

```text
scheduler:  prepare A ─── prepare B ─── prepare C
runner:             execute A ─── execute B ─── execute C
output:                         commit A ─── commit B
```

## Future 和提交序列

每个异步执行需要一个不可变的 execution record。

```python
record = ExecutionRecord(
    sequence=next_sequence(),
    plan=freeze(plan),
    input_buffers=retain(inputs),
    reservations=retain(reservations),
)
future = runner.submit(record)
completion_queue.put(future)
```

scheduler 可以构造下一个 plan，但不能修改 record 中的 plan、metadata、输入 buffer 或 reservation。完成事件按照序列或 request-level 依赖提交。

## 双重状态

异步系统中同时存在：

- logical state，scheduler 看到的已提交请求状态。
- in-flight state，设备或通信操作正在使用的状态。

新计划只能读取 logical state，除非它明确等待 in-flight state 完成。不能把“已经提交到执行队列”当作“已经完成并提交请求状态”。

```text
logical committed state
        ↓ submit
in-flight execution state
        ↓ completion
logical committed state'
```

## 资源生命周期

每个异步对象都要有引用计数或等价的完成规则。资源释放至少等待：

- runner 不再读取输入 buffer
- 设备不再写入输出 buffer
- 通信不再使用 state buffer
- output processor 不再读取结果
- scheduler 不再使用 request metadata

```python
future.add_done_callback(lambda _: release(record.input_buffers))
future.add_done_callback(lambda _: release(record.reservations))
```

回调本身也需要串行化或使用线程安全的状态提交接口。

## 并发访问规则

建议给请求对象划分访问阶段。

- scheduler 可以读取快照和写入下一计划标记。
- runner 只能读取冻结的执行输入。
- output processor 只能处理已经完成的结果。
- commit 负责修改跨 step 的请求状态。

多个线程或任务不应直接修改同一请求的 token 列表、cache 长度和终止状态。

## 取消和超时

取消请求可能发生在：

- 计划构造前
- submit 前
- submit 后但未开始执行
- 执行中
- 执行完成但尚未交付

取消处理要检查 execution record 的状态，并定义哪些操作可以取消，哪些只能等待完成后丢弃结果。即使结果被丢弃，资源也必须在完成通知后释放。

```python
def request_cancel(request):
    request.cancel_requested = True
    for record in request.in_flight_records:
        record.cancel_or_discard()
```

## 背压和队列

异步队列过长会隐藏资源不足，使延迟和内存持续增长。需要限制：

- 未完成 execution record 数
- 每请求未交付输出量
- 等待 commit 的完成事件数
- 传输中的状态量

scheduler 应根据这些上限降低接纳速率或暂停生成，而不是继续填充队列。

## 正确性验证

- 同步和异步路径在相同 seed 和请求合同下输出一致。
- completion 到达顺序变化不会导致 request id 对错。
- 取消发生在各个异步阶段时都不会泄漏资源。
- 下一计划不会读取未提交的 token 或 cache 长度。
- buffer 在最后一个使用者完成前不会释放。
- 进程退出和 worker 重启可以等待或清理所有未完成记录。
