# ModelRunner

ModelRunner 持有编译产物、权重、设备缓存和临时缓冲。Executor 将服务侧 batch 交给 Runner，Runner 校验快照、绑定 L3 参数、执行前向并返回结果。上层收到确认结果后推进请求进度并交付输出。

## 从 batch 生成执行参数

| 服务侧信息 | Runner 生成或取得的参数 |
| --- | --- |
| 请求 ID、generation、阶段 | 有效执行行到请求的映射，各行所属阶段及输出是否需要采样 |
| prefill chunk 或已确认的 decode token | 打包后的 token IDs、请求行偏移和绝对位置 |
| 每组逻辑页和缓存分区 | 各 rank 的可读页表、本步写入槽、滚动窗口与有效长度 |
| 采样、约束和投机配置 | ABI 需要的运行时参数、合法输出位置和输出类型 |
| 现有设备状态 | 常驻权重与缓存句柄、请求私有状态槽和本步独占输出缓冲 |

若 ABI 使用普通定长页，token 的逻辑位置 `p` 映射到逻辑页 `p // page_size` 和页内偏移 `p % page_size`。例如每页 4 个位置、物理页表为 `[20, 7]` 时，位置 5 落在物理页 7 的第 1 个偏移。只有物理池明确以等长连续槽编号时，才能将其写成 `7 * 4 + 1`。压缩、滚动和分 rank 状态各自使用布局约定，不能直接套用这组地址计算。

请求的物理状态槽在其存续期间保持稳定。batch 的行顺序可以改变，也可以重新分组。每次绑定都用请求身份、generation 与当前页表核对槽归属。状态槽回收前需确认旧任务和输出消费者已完成。

## 同步执行的最小实现

伪代码用一个已持有页引用的 batch 快照执行一步。上层持有的状态引用覆盖结果确认，Runner 持有的临时引用覆盖前向和结果复制。`select_entry`、`lower` 等表示 Runner 内的职责，实际 PyPTO 调用与参数顺序以部署版本和编译产物为准。

```python
def run_batch(step):
    entry = model_abi.select_entry(step.phases)
    batch = lower(step, entry)  # token、位置、读页、写槽、有效输出行
    entry.check(batch, step.request_generations)

    lease = acquire_buffers_and_state(step)
    try:
        task_args = lease.task_args(entry)
        task_args.stage(batch.host_inputs)
        task_args.clear_outputs()
        args = bind_in_abi_order(entry, task_args, resident_weights, batch.device_views)
        worker.run(entry.compiled, *args, config=entry.run_config)

        output = read_valid_rows(lease.outputs, batch.output_rows, entry.output_kind)
        result = copy_and_map_to_requests(output, batch.row_to_request)
        result.attach_state_progress(batch.tentative_state_ranges)
        return result
    except Exception as error:
        # 无法确认设备已停止时，由 Worker 保留 lease 直到完成或隔离。
        lease.handle_failure(error, batch.tentative_state_ranges)
        raise
    finally:
        lease.release_if_safe()
```

在 `unified` 模式下，混合 batch 用同一次模型调用完成，阶段和有效行由入口 ABI 表达。在 `separate` 模式下，上层将 prefill 和 decode 分成各自的子批，每个子批走对应入口。

例如同一步包含请求 A 的末块 prefill 和请求 B 的普通 decode。A 输入位置 4、5，B 输入位置 9，打包后的请求行偏移为 `[0, 2, 3]`。本步 `B=2`、`R=3`。如果 ABI 只为每个需要采样的请求输出末行，采样位置对应输入行 1 和 2。结果映射为 A、B 各一个输出，写入范围分别是 `[4, 6)` 和 `[9, 10)`。即使入口内部分配了 4 行缓冲，第 4 行也没有请求归属。若 logits 被压到两个输出行，使用该入口指定的输出行映射。

## 末块 prefill 到首步 decode

1. 中间 chunk 只写入本轮状态并推进已完成的输入区间。采样输出只取 ABI 指定的有效行。
2. 末块成功后采样首个输出 token，或者读取入口已经采样的结果。按 ABI 初始化后续 decode 需要的附加状态，例如设备常驻的最近 token、候选生成状态或模型私有状态。
3. 下一步消费已确认的 token 和状态。若首 token 还需要进入模型才能写入其 KV，缓存已确认长度仍停在本次前向实际写入的位置。请求的已输出 token 数与设备状态进度分别维护。
4. 若一次 decode 返回多个候选，按已接受范围确认输出和设备状态。恢复或隔离被拒绝的写入，之后再允许下一步读取或前缀复用。

用至少两步 decode 验证位置和状态续接。再用多请求换序、长输入分块、前缀命中、请求槽复用与 spec 规定的混合模式检查实际 ABI。采样在模型入口内完成时，以 ABI 返回的采样结果为准。选择 host 采样时，按契约返回 logits 或候选，并保持每请求的采样顺序。
