---
id: "opt-stream-backpressure"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-api-output", "opt-cost-admission", "opt-fault-recovery"]
sources: ["https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/user-guide/online-serving.md", "https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/serving/sched/scheduler.py"]
tags: ["api-output", "stream-backpressure"]
---

# 流式背压与慢客户端隔离

## 改动与适用

before 慢消费者让 token/事件无限积压，或网络发送阻塞调度线程；after 每连接有界输出缓冲，独立发送，并将超限/断连反馈到请求生命周期。适用于模型已生成而客户端可见延迟持续扩大、内存随长 SSE 增长；单纯设备慢不是此机制。

## 支持状态与实施

服务已有 SSE 输出合同，材料未证明队列、断连检测和取消链路的具体限额。先画 token 产生→engine→adapter→socket 的队列与所有权，记录字节、元素数和最老事件年龄。已有上限则查是否只限制请求数；无隔离时把网络发送移出调度热线程，接入有界队列与明确超限策略，不创建每 token 无限任务。

可合并相邻尚未发送文本增量，但不能丢 token、重排 tool-call/usage 或吞掉错误。队列满时按服务合同选择短暂等待、暂停该请求后续调度或终止慢连接；暂停是否安全取决于 scheduler 能否独立 hold 请求。断连先逻辑取消，再等待在途完成后释放 KV/state，不能直接回池。

## 调节与组合

以字节和年龄同时约束，长文本事件大小差异会使元素数失真。有限扫描缓冲、合并粒度与超限时长，观察快连接是否被同一 event loop/锁拖慢；与[增量输出](incremental-output.md)组合时保留首 token 低延迟。业务重试应受预算限制，避免被断开的慢请求重新排成洪峰。

## 验证与退出

注入慢读、完全不读、读到一半断连与大量长连接；同时保留快消费者。验证队列/Host 内存有界、取消只作用本请求、最终 usage 和结束原因一致、设备资源在排空后释放。分开报告生成完成、队列等待和客户端接收。若快请求 SLO 恶化、取消泄漏或资源无法证明可回收，关闭新暂停策略并保留有限终止路径。

## 精确来源与缺口

[在线服务：请求、流式事件和 usage](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/user-guide/online-serving.md) 支撑 SSE 完成合同；[scheduler.py：SchedulerConfig 与 Scheduler](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/serving/sched/scheduler.py) 的 hold_request/resume_request/abort_request 是可核查接线点，不代表 HTTP 已调用。具体 HTTP→engine 取消代码与网络缓冲需在目标版本另核，本库不虚构背压开关。
