---
id: "impl-async-dispatch"
kind: "implementation"
status: "complete"
evidence_level: "source-reviewed"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["chain-decode-pipeline", "opt-host-device-overlap", "wf-device-plan"]
sources: ["references/source-registry.md#src-pypto", "references/source-registry.md#src-simpler", "references/source-registry.md#src-serving"]
tags: ["pypto", "simpler", "async", "result", "wait"]
---

# PyPTO / Simpler 异步提交与安全回收

## 适用版本与实际对象

以下是静态审阅锚点，非部署组合推荐：PyPTO `15b212fcb69fc5133a2b288fc2f07637653c1daa`、Simpler `31f9e72ee6832cd198b77df18c1c305e7fd83676`、pypto-serving `61b350e01a57afe9aea4a15af648f3a09f170049`。
它们是各仓 checkout 身份，尚未证明作为一组装载运行兼容；设备验证阶段需按目标 PyPTO pin 核对实际二进制。

| 对象 | 提交与完成 | 已见约束 |
| --- | --- | --- |
| PyPTO DistributedWorker | submit(compiled, *args, config=...) → DistributedRunHandle；handle.result() | done 是属性；两帧 metadata，有界复用；two-pass capture 同步退化 |
| Simpler 原生 Worker | submit(callable, args=..., config=...) → RunHandle；handle.wait() | 图构建同步，admission 可阻塞；设备图可保持顺序运行 |
| serving 内部包装 | _submit_l3 → PendingL3Dispatch；pending.wait() | 调用底层 result 后回收临时上传；这是内部接口 |

源码见 [PyPTO](https://github.com/hw-native-sys/pypto/blob/15b212fcb69fc5133a2b288fc2f07637653c1daa/python/pypto/runtime/distributed_runner.py)、
[Simpler](https://github.com/hw-native-sys/simpler/blob/31f9e72ee6832cd198b77df18c1c305e7fd83676/python/simpler/worker.py)、
[serving dispatch](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/model/common/runner/l3_dispatch.py)。

## 最小接线：先隐藏独立 Host 工作

以下片段仅适用于已完成初始化、程序注册和 ABI 校验的 PyPTO DistributedWorker；不负责构建 worker，不是独立 NPU benchmark：

```python
pending = worker.submit(compiled_decode, *immutable_step_args, config=run_config)
# 只准备不依赖此次 token 的字段；不可修改 immutable_step_args 背后的内存。
independent_next = prepare_independent_metadata()
pending.result()  # 成功发布后才能消费本步输出。
consume_and_bind_token_dependent_fields(independent_next)
```

上述 prepare/consume 是业务回调，不是 PyPTO API。没有独立工作时继续同步路径。
asyncio 服务不要把阻塞 result 直接放到事件循环；沿用一个有界执行/回收工作线程或业务现有执行器，不为每 token 创建无限线程。

## 资源所有权表

| 资源 | 谁持有 | 允许改变/释放的时刻 |
| --- | --- | --- |
| 共享 Host 输入与 metadata | step lease | 本步所有使用结束，不能 submit 返回即覆写 |
| device 临时上传 | pending/lease | 经完成协议确认可安全释放后 |
| 输出与采样结果 | 本步与消费者 | 完成发布后读取，消费结束后复用 |
| 请求 state/KV/slot | request + in-flight lease | 逻辑取消且所有在途访问排空后，才回池 |
| worker 与编译程序 | service | 所有相关 pending 退役后才关闭 |

serving 静态镜像键不含内容版本。CPU 原址修改不会自动上传；下一步变化输入要明确更新和可见性。

## 异常与取消

- submit 抛错可能涉及部分准备/提交；只在当前接口明确未接受或已排空时释放，不能统一 finally free。
- timeout 不等于取消，不回收在途 buffer；保留句柄、引用和容量占用，交由完成或故障隔离路径。
- done 可以表示失败终态；必须调用对应 result/wait 观察错误。Simpler 原生 done 不证明 fence 后清理发布。
- 对清理/完成不确定状态，将 lease 和 worker 隔离，先恢复可证明的排空；不要让不确定页面重新分配。
- pending.wait 的临时上传管理是特定内部实现，不能据此推断所有外部请求资源已安全回收。

## 双缓冲与在途限制

第一轮保持一张设备图在途，重叠独立 Host 工作。若仍需多帧，先证明 ABI、slot 数、pending/launch 深度与内存预算一致。
PyPTO 帧数与 Simpler pipeline 控制不是同一个参数；第三次 submit 可能阻塞。不要依赖“后续 Python callback 必然进入”来解除前序等待，否则 admission 满时可死锁。

## 验证与恢复

用 静态探针 读取 checkout AST 和版本，不能替代真实初始化或 ABI 检查。
示意生命周期代码 只表达保守资源规则，未接 NPU。
正式设备验证阶段执行相应验收计划：诊断关/开分轨、故意延迟完成、取消、错误、重复等待和独立服务复验。
保留同步 reference 和开关，只有局部与服务验收都成立才晋级。


## 原能力节点的合并说明

原 cap-submit/cap-completion 已合并到本实施与异步主卡。对当前实际版本核对：submit 是否同步构图/准入阻塞、metadata/launch 帧数、诊断 capture 是否同步退化，以及 done、result/wait、资源退役分别在哪个边界。
句柄终态可能是错误；超时不等于取消；原生 done 不证明清理发布。源码表面检查只确定接口形状，运行时能力需独立验证，更新 backend/拓扑/版本或诊断模式后重新核查。
对 forked L3 的共享 Host 输入，按 buffer_set.py 要求在 worker fork 前预分配所有 frame，运行中复用；不能在 submit 之间临时新建 shared tensor 并假设 worker 可读。
