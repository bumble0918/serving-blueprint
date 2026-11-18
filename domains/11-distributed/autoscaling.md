---
id: "opt-autoscaling"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["opt-state-affinity", "opt-warmup-cache", "opt-fault-recovery", "opt-platform-health"]
sources: ["https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/user-guide/multi-node-routing.md", "https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/weight-staging.md"]
tags: ["distributed", "autoscaling", "replica", "drain"]
---

# 副本伸缩、预备容量与安全排空


## 具体改动与适用

将固定副本数改为有上限、考虑加载时间的伸缩控制，或先增加预备副本与排空流程，避免突发时临时扩容尚未 ready、缩容时截断请求。
有明显流量变化、模型加载昂贵或多租户资源池时值得尝试；稳定饱和负载下弹性控制未必降低成本。
这张卡关注完整 replica 的容量；一个 TP/EP group 是不可拆的伸缩单位，不是任意归还一张卡。

## 支持情况与最小使能

先确认部署管理器有声明的设备池、启动/停止接口、readiness、draining 与失败槽位状态。
没有自动控制器时也可先实现人工增减和排空；审阅的 Serving router 具备显式增减能力，但文档明确不会自主决定扩容，不能把它叫成已有 autoscaler。
P/D 模式的外部进程管理与普通 launchable replica 不同，不能直接混用同一 hosts 配置。

## 控制与实施步骤

1. 量出冷/热启动、权重读取、编译/预热到 ready 的分布，选择预测/提前触发或保留少量 warm 容量；负载信号用排队和 SLO 风险，CPU 利用率不是唯一代理。
2. 新副本只在模型身份、缓存/编译准备和引擎循环正常后加入路由；限制同时启动数，避免共享存储/CPU/编译峰值冲垮运行实例。
3. 缩容先标 draining、停止新 session/请求并解除未来 pin，等待现有流和状态访问完成后停进程；超时走故障隔离，不直接宣布设备可用。
4. 对 ready/starting/draining/unconfirmed 分别计数，以 boot identity 防止旧健康消息复活新进程。
5. 扩缩阈值加滞回与最小驻留时间，记入模型加载、cache 变冷和重 prefill 成本；保留手动上限与关停路径。

## 验证、调节与退出

重放突发上升、短尖峰、缓慢下降与启动失败，检查是否振荡、超过设备预算、重复分配卡或丢失在途响应。
观测 queue、ready 延迟、超 SLO 请求、空闲卡时、额外预热成本和每成功请求资源成本；与同峰值预算固定部署比较。
若启动时间超过可预见窗口，改为预备容量或固定规模，而非持续触发无效冷启动。安全排空机制仍应保留。

## 精确来源与剩余缺口

- [Serving router](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/user-guide/multi-node-routing.md)：“Capacity”“Growing and shrinking at runtime”“Limits”给显式 replica 管理和 stop-unconfirmed 行为。
- [Serving weight staging](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/weight-staging.md)：启动并发会放大 Host 中间内存和权重 IO。
本卡中的反馈/预测控制器是设计候选，不提供未经核查的 autoscale 配置项；未执行任何副本启动或停止。
