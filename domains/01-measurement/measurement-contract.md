---
id: "opt-measurement-contract"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-measurement", "opt-critical-path-attribution", "opt-cost-lower-bound", "opt-platform-health"]
sources: ["https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/user-guide/online-serving.md", "https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/profile.md"]
tags: ["measurement", "measurement-contract"]
---

# 冻结质量、负载与测量合同

## 用途与进入条件

这是诊断与验收方法，本身不减少服务执行时间。要解决的是 before 用不同 token 数、缓存状态或资源分母比较，after 在同一质量/SLO/资源合同下比较可复现样本。所有候选适用；探索性 trace 可以先采，但不得把探索后挑选的门槛包装成事前验收。

## 从当前状态进入

先列 harness 已记录的字段，补缺项而非另写一套 benchmark。现有服务提供请求与指标入口，但本库没有证明你的压测客户端会记录取消、拒绝或最后一字节。无 harness 时先实现请求级事件表；已有未启用的日志只采必要边界；已启用则核对客户端和服务端时钟、ID 和单位。

## 实施与调节

1. 固定权重、模板、采样、EOS/长度规则、源码/二进制、工具链、硬件与全部副本资源；保存负载 trace 和请求 ID。
2. 同时记录输入/输出长度联合分布、到达模式、突发、并发与缓存冷热。开放到达流按计划时间发请求，保留排队；封闭并发另列，不用完成更快导致更多发请求来偷换负载。
3. 定义 TTFT、逐 token 间隔、完成、错误/拒绝/取消、SLO goodput 与资源峰值的分母。模型生成完成和客户端可见完成分开；性能窗口包含的有效请求集合可追溯。
4. 看候选结果前冻结质量、状态、统计量、重复/配对、噪声和资源门槛；预热、冷编译与正式窗口分轨。

## 观测与退出

检查是否丢失失败请求、强制长度与自然 EOS 是否混算、客户端是否成为瓶颈。用原始请求表重算汇总；尾延迟、goodput、成功任务成本都能解释。身份或请求集合不一致就停止比较，修复采集后重跑，不能靠删样本补救。

## 精确来源与缺口

[在线服务：请求、流式事件和 usage](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/user-guide/online-serving.md) 支撑请求/流式合同；[服务 Profile：采集边界与在线请求](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/profile.md) 支撑诊断采集，不能证明正式分数无扰动。到达模型、统计规则和业务质量集须由目标任务冻结，现有材料没有提供通用默认阈值。
