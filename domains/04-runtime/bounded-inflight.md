---
id: "opt-bounded-inflight"
kind: "optimization"
status: "retired"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["opt-host-device-overlap", "impl-async-dispatch"]
sources: []
tags: ["runtime", "bounded-inflight"]
---

# 已合并：有界在途与完成回收

## 退休与跳转

本薄卡的资源准入、在途容量和完成回收已合并到[异步主卡的有界准入分支](host-device-overlap.md)与[异步实施](../../implementations/runtime-simpler/async-dispatch.md)。保留稳定 ID 供旧索引与链接解析，不作为独立优化重复选择。

superseded-by: opt-host-device-overlap。合并没有扩大已验证能力；没有设备收益证据，具体容量仍以匹配版本和实际 backend 为准。
