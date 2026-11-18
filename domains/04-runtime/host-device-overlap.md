---
id: "opt-host-device-overlap"
kind: "optimization"
status: "complete"
evidence_level: "source-reviewed"
reviewed_on: "2026-11-12"
owner_role: "serving-optimization-maintainers"
related: ["diag-decode-idle", "impl-async-dispatch", "chain-decode-pipeline", "opt-persistent-metadata", "opt-stable-state-slots", "exp-qwen3-14b-chain-smoke"]
sources: ["https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/model/common/runner/l3_dispatch.py", "https://github.com/hw-native-sys/pypto/blob/15b212fcb69fc5133a2b288fc2f07637653c1daa/docs/en/dev/06-persistent-l3.md"]
tags: ["runtime", "async", "host-device-overlap"]
---

# 重叠 Host 准备与设备执行

## 当前支持与入口选择

先沿实际 Runner 检查：无 split prepare/dispatch/reclaim 时先实现资源所有权与接线；已有 submit 但热路径仍同步等待时按[实施](../../implementations/runtime-simpler/async-dispatch.md)引入独立准备；已启用则只分析暴露时间与有界回收。[l3_dispatch.py：内部提交与 wait 回收](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/model/common/runner/l3_dispatch.py) 的 _submit_l3/PendingL3Dispatch.wait 支撑内部包装，不能推断所有模型已启用。[Persistent L3：保留通信域而非图重放](https://github.com/hw-native-sys/pypto/blob/15b212fcb69fc5133a2b288fc2f07637653c1daa/docs/en/dev/06-persistent-l3.md) 明确图构建仍可同步；[图资源复用](dispatch-amortization.md)与本卡分开验证。

## 有界准入与完成回收（合并 opt-bounded-inflight）

在提交前为 metadata frame、输入/输出、state/KV lease 和临时区取得容量令牌；完成消费/清理确认后才归还。池满时停止新准入并推进已有完成，不能依赖未来一次 submit 中的 callback 解锁当前等待。PyPTO metadata 帧限制、Simpler backend negotiated depth 与业务并发不是同一数值；沿匹配版本核查，不能统一调大。超时不释放令牌，失败/清理不明的资源进入隔离。先一张设备图在途，容量不足或回收尾部恶化时回到同步；这只补资源分支，不新增链路深化。

## 机制

检索别名：异步下发、异步提交、Host/Device 流水、asynchronous dispatch、host-device overlap。

在本步 Device 执行时，Host 处理不依赖本步输出的准备或回收，减少相邻步骤暴露的 Host 时间。
不意味着两步 token 计算可无依赖并行，也不要求多个模型图同时在设备运行。

## 适用与排除

[诊断](../../diagnostics/decode-idle.md) 已证明有 ready 请求且 Host 工作位于设备空洞；当前接口允许正确持有输入、输出和状态。
排除设备已饱和、无独立准备、显存无法支持额外工作集、诊断模式使提交同步、或资源所有权无法证明的情况。

## 有限候选

- A：保持设备串行，只在一次 submit 与 result 之间执行独立 Host 准备。
- B：为下一步 metadata 建不可变快照/独立 buffer；token-dependent 字段在结果发布后绑定。
- C：完成后的非关键回收移到有界阶段，资源仍计入容量；不能无限拖延。
每次只改变一个机制。确认 A 有暴露时间和收益，再考虑 B/C；不要先扩大所有 runtime 深度。

## 不变量与代价

mutable args 在完成前不得覆盖；请求集合和映射按 step 快照固定。取消只停止后续调度/响应，不自动证明在途设备访问已结束。
下一步 token、位置推进和提交边界必须等待对应结果可见。metadata 双缓冲不允许两个 buffer 都被在途读者占用后仍覆写。
额外内存为 frames × metadata/scratch，加延迟释放资源；增加锁/线程/轮询也可能恶化尾延迟。

## 证明与否决

正确性覆盖连续 decode、不同长度、EOS、取消幸存者、槽位复用、超时和失败清理。
时间线证明独立 Host 区间确实与 Device 重叠，并测 submit 自身是否阻塞。
同合同比较 ITL 分布、TTFT、SLO goodput、Host CPU、峰值内存与错误。收益须超过预冻结噪声标准，局部 gap 下降不自动晋级。
若内存/尾延迟/质量越界，或额外开销超过隐藏时间，拒绝并恢复同步 reference。

## 组合与证据

可与持久 metadata、稳定 state slot 组合，但需分别隔离和组合复验。设备 early dispatch 属于另一层，不能作为 Host overlap 生效证据。
[实施](../../implementations/runtime-simpler/async-dispatch.md)；[完整链路](../../workflows/chains/decode-pipeline.md)。
本卡内容已完整，接口事实为静态审阅；没有本库实测性能结论。

## Forked L3 的共享内存前提

审阅版 Serving 的 buffer_set.py / resolve_l3_arg 要求传给 forked L3 worker 的 Host 共享 tensor 在 worker fork 前分配。先预分配所需 frame/snapshot，再启动 worker，运行中只复用；fork 后才新建 shared tensor 并不足够。增加帧或更换底层共享存储需按生命周期排空并重建相关 worker，不把普通 Python 新对象当作远端可读的新 buffer。此限制仅指该 L3 共享 Host 路径，不外推至所有上传 API。


## 同步路径的有界反例

Qwen3-14B短请求案例从真实profile的终态decode调用观察出发，关闭已有异步调度，在固定六样本smoke中通过冻结采用规则。新候选未重计NPU派发，跨层时钟未校准，整体资源合同另有历史失败，不能单独证明少一次decode造成收益或同步普遍优于异步。探索应允许关闭初始机制，并以当前负载的正确性与干净端到端复测决定采用；本卡证据等级不因该案例升级。
