---
id: "opt-fault-recovery"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["opt-host-device-overlap", "opt-autoscaling", "opt-bounded-inflight", "opt-pd-balance"]
sources: ["https://github.com/hw-native-sys/simpler/blob/31f9e72ee6832cd198b77df18c1c305e7fd83676/docs/design/run-completion-fence.md", "https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/user-guide/pd-disaggregation.md", "https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/user-guide/multi-node-routing.md"]
tags: ["distributed", "recovery", "cancellation", "lease"]
---

# 在途失败隔离、取消传播与有界恢复


## 具体改动与适用

把“一超时就释放／重试”的请求处理改成能区分业务终止、设备终态、状态退役和资源释放的协议，减少故障后的资源滞留、重试放大与错误复用。
这是可靠性和稳定容量机制，不预设健康路径更快；实现代价必须计入正常 ITL/CPU 开销。
适用于本地异步、跨 rank、跨节点传输或长连接服务。

## 支持检查与状态边界

确认 API 断连是否通知 scheduler，scheduler 是否停止后续 step，worker 是否仍有 pending，allocator 是否知道所有读写者。
未具备故障清理接口时，把不确定资源标 quarantine 并限制新准入；不要以应用回调消失或异常已捕获作为排空证明。
保留独立的 request identity、execution attempt、worker boot identity，拒绝迟到的旧完成事件修改新请求。

## 如何实施

1. 将取消沿 API→队列→已准备 step→worker/transfer lease 传播；尚未提交可撤销，已提交只抑制后续工作/响应并等待确定的退役。
2. 每条 terminal/release 路径做幂等处理，记录谁仍持有状态；清理部分失败时停止自动重试 release，避免双释放。
3. deadline 分为排队、执行、传输进度和总请求合同；更长的合法执行不能被短 handoff 超时误杀。
4. retry 前先判断请求是否已开始、输出是否已发布、旧 attempt 是否还运行。无可证明的 checkpoint/frontier 不做“接着生成”。
5. 熔断/摘除只阻止新请求，不证明旧进程和设备已退出；只有 owner 确认 stop/drain，设备槽才可重新分配。
6. 对重试设次数、总预算和抖动，避免故障时所有客户端同时重放长 prefill；不得静默丢弃失败样本来提升 goodput。

## 调节与验证

先把隔离、排空和恢复串行做对，再调回收批量、故障检测周期和备用容量。过短的健康探测阈值会反复驱逐正常实例。
故意延迟一个 rank、模拟清理失败、取消在途请求、重启节点、注入旧 epoch 与重复 release，确认幸存者不受污染。
观测恢复时间、在途/隔离内存、pending 是否持续增长、错误率、重试成本和正常路径开销；异常后再跑新的独立请求验证可复用性。
若恢复不能证明安全，保留 quarantine/人工处理并明确不可用容量；不能用“恢复更快”交换状态隔离。

## 精确来源与边界

- [Simpler completion fence](https://github.com/hw-native-sys/simpler/blob/31f9e72ee6832cd198b77df18c1c305e7fd83676/docs/design/run-completion-fence.md)：设备完成、结果发布与清理的边界，不同 backend 需重新核查。
- [Serving PD](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/user-guide/pd-disaggregation.md)：请求/boot/plan 身份、stop-confirmation 和 QUARANTINED/RELEASED 的区别。
- [Serving router](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/user-guide/multi-node-routing.md)：“Readiness and Failover”“Growing and shrinking”区分摘除、地址不可达和 stop 确认，router 不自动 retry。
本卡不保证通用故障恢复 API 已存在；各模型/传输需补 adapter，设备错误后回收边界仍需专项验证。
