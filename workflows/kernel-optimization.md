---
id: "wf-kernel-optimization"
kind: "workflow"
status: "complete"
evidence_level: "source-reviewed"
related: ["diag-kernel-bottleneck", "dom-kernels", "impl-pypto-optimization-entry"]
tags: ["kernel", "operator", "baseline", "device"]
---

# PyPTO Kernel 优化链路

1. 读取任务合同和 `diagnostics/kernel-bottleneck.md`，确认 operator、metric 和真实 entry。
2. 固定 reference、comparator、shape、有效工作、state、设备、toolchain、warmup、rounds 和输出边界。
3. 运行原始 correctness 和 stable baseline，保存 raw samples。
4. 读取 `domains/09-kernels/` 的一张机制卡，检查适用条件和反例。
5. 使用 `implementations/pypto/optimization-entry.md` 检查实际 API、生成物、ABI 和 runtime。
6. 先编译和检查生成代码，再运行受影响 case 的 correctness、state、resource 和 failure regression。
7. 关闭诊断采集，在原 metric 上做匹配 A/B，区分 stage、capacity、compile 和完整 operator 结果。
8. 更新 `feedback/`，按照 `validation/pypto-optimization.md` 决定接受、拒绝、回滚或未决。
