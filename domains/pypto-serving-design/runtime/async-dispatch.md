# 设备异步下发

`DistributedWorker.submit` 返回完成句柄，使 Runner 在设备执行期间可以准备其他独立工作。整个链路有三个可独立验证的能力，即 Host 提前准备、L3 异步提交和独立结果回收。服务侧提前排程可以与这些机制组合，接口和状态进度沿用通用设计。

## 准备、下发和回收

| 阶段 | 可以进行的操作 | 交接条件 |
| --- | --- | --- |
| Prepare | 冻结请求顺序、generation、形状及已获得引用的地址元数据 | 获得缓冲槽后才写入槽内数据 |
| Late bind | 绑定真实 decode token、修正有效位置、形成约束和投机状态参数 | 等待所需的前序结果，或依据已验证的同组设备顺序消费常驻状态 |
| Submit | 将 callable、有序实参和运行配置交给 L3 Worker | 在途记录持有句柄、执行槽、临时上传和状态引用 |
| Completion | 在回收路径等待句柄，验证结果身份与有效输出范围 | 设备已完成相关读写，结果由当前请求的 generation 接收 |
| Reclaim | 提取结果并交给调用方，清理临时资源并归还缓冲 | 结果消费者不再引用缓冲，状态页引用按其持有关系释放 |

`prepare` 可以构造独立的描述对象。若 decode 依赖上一轮采样或投机接受数，准备阶段记录依赖，`late bind` 再使用真实 token 和位置。设备侧直接保留下一步输入时，要验证该入口的写入、下一步读取和失败处理使用同一依赖协议。

## 双缓冲执行示例

```text
时间 →        1                 2                  3
槽 A          绑定并下发 N      等待完成           读取结果后归还
槽 B                            准备 N+1            绑定依赖并下发 N+1
```

N+1 若使用独立状态，可以更早下发。若 N+1 消费 N 的 Host 采样结果，先回收 N 并完成采样，再绑定 N+1。设备依赖控制的是执行顺序，Host 和设备的重叠仍应从 trace 验证。

```python
def dispatch(prepared):
    # 调用方只传入依赖已满足的计划。
    lease = slots.acquire(prepared.step_id % 2)
    try:
        batch = late_bind(prepared, completed_dependencies)
        args = stage_and_bind_in_abi_order(batch, lease)
        handle = worker.submit(batch.compiled, *args, config=batch.run_config)
    except Exception as error:
        lease.handle_submit_failure(error)
        raise
    return PendingStep(batch, handle, lease)


def reclaim(pending):
    try:
        try:
            pending.handle.result()  # 等待该版本定义的设备完成点
        except Exception as error:
            pending.lease.handle_execution_failure(error)
            raise
        result = copy_output_and_state_progress(pending)
        return result
    except Exception as error:
        reject_unconfirmed_step(pending, error)
        raise
    finally:
        pending.lease.release_if_safe()
```

伪代码中的 `lease` 持有本步参数、输出缓冲和 cache 页引用。调用方按请求依赖顺序提交已复制的结果，逐请求核对取消状态和 generation，丢弃失效结果并保留同一批中的有效结果。将该步临时输入的释放与输出槽和状态页的归还分别处理。延后提交的状态由上层保留页引用，异步消费共享输出时保留输出槽，直至相应消费者完成。

## 取消、失败和关闭

- 提交前取消时释放准备阶段的资源。设备已接收的任务继续持有引用，确认完成后丢弃已取消请求的输出和未确认的状态，并通过对应生命周期释放资源。
- 确认 runtime 未接受任务时可直接撤销本步预留。任务可能已经下发或完成状态不明确时，隔离受影响的槽、写入区间和 Worker，等待完成或按 runtime 规则排空。已发生的状态写入按 ABI 回滚、重建或隔离。
- 收到完成结果时校验 step 身份、request generation 和有效写入范围。只有依赖已确认的结果能推进状态。因失败而失效的后续任务需要丢弃结果并回收各自引用。
- 停止时停止新提交，排空已接收任务并完成结果回收，再关闭 Worker 和常驻状态。同一在途记录只归还一次。

## 验证

先用相同模型、形状、输入与采样约定比较同步和异步输出及状态进度。注入迟到完成、取消、提交失败、执行失败和槽位竞争，检查依赖是否被阻断、资源是否在正确时点归还。分别记录 prepare、submit、设备执行、wait 和结果读取的时间。设备执行重叠由 trace 确认，服务收益回到同负载端到端指标。
