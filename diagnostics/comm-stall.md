---
id: "diag-comm-stall"
kind: "diagnostic"
status: "linked"
evidence_level: "source-reviewed"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["opt-comm-overlap", "opt-parallel-topology"]
sources: ["references/source-registry.md#src-serving", "references/source-registry.md#src-simpler", "references/source-registry.md#src-lib", "references/source-registry.md#src-playground"]
tags: ["comm-stall"]
---

# 通信与 rank 偏斜

## 症状与必要测量

保留全 rank、消息/epoch、排队与依赖；最快 rank 的算子统计不能代替分布式服务完成。

## 判别与反例

先排除没有可执行请求、冷编译、profiler 扰动、不同负载和时钟未对齐；再用隔离探针验证因果。
相关性不足时输出“下一项测量”，不要直接修改。设备 busy 并不证明有效计算，Host wait 也不自动证明 Host 瓶颈。

## 输出与边界

输出包含负载/制品身份、症状时间窗、候选原因、反证与置信度；关联优化卡是备选，不是必须执行清单。
当前为基础诊断入口，完整树和实施会按关键链路深化。单次 trace 不充当正式稳态分数。
