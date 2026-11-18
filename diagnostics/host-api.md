---
id: "diag-host-api"
kind: "diagnostic"
status: "linked"
evidence_level: "source-reviewed"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["opt-incremental-output", "opt-tokenization-pool"]
sources: ["references/source-registry.md#src-serving", "references/source-registry.md#src-simpler", "references/source-registry.md#src-lib", "references/source-registry.md#src-playground"]
tags: ["host-api"]
---

# Host 与输出开销

## 症状与必要测量

分开 tokenizer、模板、事件队列、全历史 decode、线程切换、慢消费者与真实 NPU 等待。

## 判别与反例

先排除没有可执行请求、冷编译、profiler 扰动、不同负载和时钟未对齐；再用隔离探针验证因果。
相关性不足时输出“下一项测量”，不要直接修改。设备 busy 并不证明有效计算，Host wait 也不自动证明 Host 瓶颈。

## 输出与边界

输出包含负载/制品身份、症状时间窗、候选原因、反证与置信度；关联优化卡是备选，不是必须执行清单。
当前为基础诊断入口，完整树和实施会按关键链路深化。单次 trace 不充当正式稳态分数。

采集与关联方法见 [端到端 Trace](e2e-trace.md)；按当前问题选择窗口，区分工具检查与真实设备证据。
