---
id: "scn-batch-churn"
kind: "scenario"
status: "complete"
evidence_level: "source-reviewed"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["chain-state-churn", "diag-state-maintenance", "opt-stable-state-slots", "impl-state-layout", "exp-qwen-report"]
sources: ["references/source-registry.md#src-qwen-report", "references/source-registry.md#src-playground"]
tags: []
---

# 大状态请求进出与槽位复用

## 场景与合同

模型包含较大的卷积/递推 state，continuous batching 频繁插入、完成、EOS 或取消。
state、attention KV、逻辑 batch row 与物理 slot 分别建模；某些模型没有大状态，不套用报告的 MiB 常数。
记录每种状态的层数、shape/dtype、padding、每请求字节、有效 token 边界，以及请求加入/退出时间。

## 代表负载

- 稳定满 batch：确认新增间接寻址是否有纯计算代价。
- 不同输出长度交错完成：暴露压紧/重排和新请求初始化。
- 取消/异常与幸存请求：暴露在途读写、引用与 slot 复用。
- 接近容量与跨 prefill/decode：检验状态初始化、回收和 KV 独立分配。
固定请求 trace/seed 与有效输出，分别标注正常与压力负载，不用低 churn 测量代替该场景。

## 路径与证据

完整链路 → 维护诊断 →
稳定槽位 → 映射 ABI。
Qwen 历史报告证明状态维护值得关注，未证明稳定槽位策略已实现或获益；本库尚未真机验证。
