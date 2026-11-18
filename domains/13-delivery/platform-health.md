---
id: "opt-platform-health"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["opt-measurement-contract", "opt-cpu-affinity", "opt-autoscaling", "opt-fault-recovery"]
sources: ["https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/profile.md", "https://github.com/hw-native-sys/simpler/blob/31f9e72ee6832cd198b77df18c1c305e7fd83676/docs/dfx/pmu-profiling.md", "https://github.com/hw-native-sys/simpler/blob/31f9e72ee6832cd198b77df18c1c305e7fd83676/docs/hardware/chip-architecture.md"]
tags: ["delivery", "platform", "health", "interference", "power"]
---

# 平台健康、频率与共享资源干扰控制


## 具体改动与适用

把“运行一次就比较”的实验改为记录实际平台状态、识别共享干扰、在可比条件下重复测量；线上则用健康信息避免把请求路由到持续异常实例。
适用于性能漂移、多副本共机、热/功耗限制、CPU/网络/存储争用或频繁启动失败。它是稳定性与归因方法，不是默认提高频率或修改硬件功耗上限。

## 支持检查与观测边界

先按分配系统确认可用设备和其他工作负载，记录型号/容量、拓扑、驱动/固件/CANN、内核/CPU 和模型精度。
使用已安装平台的只读监控取得频率、温度、功耗、HBM、错误/重置和进程状态；字段和工具选项随型号版本核查，不给所有 Ascend 型号一套固定命令或阈值。
记录 Host CPU/NUMA、线程池、内存页错误、网络和存储状态，与请求 trace 对齐；单次空闲快照不能排除测量窗口内干扰。

## 具体实施与调节

1. 将健康与身份快照绑定每次 reference/candidate 运行，记录采集时间和缺失字段；不把 unknown 当正常。
2. 在实验授权资源内隔离或控制共运行任务；先配对/交错 reference 与 candidate，发现温度/负载漂移则按预定规则重复或标无法判定，不挑最快样本。
3. 对线上实例定义 ready、degraded、draining 和 unavailable，阈值由平台/服务合同确定；短时测量波动不直接终止设备任务。
4. 修复可证明的环境问题，例如 Host 线程过度订阅、远 NUMA 分配、反复加载或诊断热点；每次只改一种资源策略。
5. 对需要更改频率、功耗、驱动或设备复位的操作另按运行授权处理，本库建议不等同执行许可。

## 验证与退出

检查健康探测自身开销、采样丢失、错误节点摘除与恢复，确认不会把正常长请求误判为挂起。
报告包括全部有效/失败/干扰运行、稳态 goodput/延迟以及恢复耗时；若环境不可比，保留观测并标未决，而非修改噪声门槛。
无设备指标时可以继续 Host 归因，但不能宣称已排除降频/互联干扰；仿真也无法证明板上健康与 cache 行为。

## 精确来源与限制

- [Serving Profile](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/profile.md)：服务/worker 诊断开关与记录，采诊断和干净性能需分开。
- [Simpler PMU](https://github.com/hw-native-sys/simpler/blob/31f9e72ee6832cd198b77df18c1c305e7fd83676/docs/dfx/pmu-profiling.md)：硬件计数采集的版本边界，不替代平台温度/功耗健康信息。
- [Simpler 芯片架构](https://github.com/hw-native-sys/simpler/blob/31f9e72ee6832cd198b77df18c1c305e7fd83676/docs/hardware/chip-architecture.md)：资源和平台差异背景，非当前机器的传感器读数。
本卡不提供未核查平台的驱动命令或可移植健康阈值；设备分配、监控与故障处置仍需目标环境的运行规程。
