---
id: "diag-e2e-trace"
kind: "diagnostic"
status: "linked"
evidence_level: "source-reviewed"
reviewed_on: "2026-11-12"
owner_role: "serving-optimization-maintainers"
related: ["diag-host-api", "diag-decode-idle", "diag-device-path", "impl-dfx", "exp-qwen3-14b-chain-smoke"]
sources: ["skills/pypto-serving-e2e-profiling/SKILL.md"]
tags: ["profiling", "cross-layer"]
---

# 端到端关联 Trace

## 何时使用

服务慢于对照、TTFT/TPOT 退化、decode 空洞或 Host/device 责任不清时，读取 完整 profiling skill。已有同制品、同配置且覆盖当前问题的证据可以复审复用。

## 输出与诊断分流

固定源码、环境与负载，采集 request → batch → invocation → rank/device 关联、原始片段、时钟依据、丢失统计和窗口范围。输出有反证和置信度的假设，沿 [Host](host-api.md)、[Decode 空洞](decode-idle.md) 或 [设备](device-path.md) 选择下一测量/优化卡。不能仅凭 ID 存在、Host wait 或最长 span 推断关键路径。

## 验证边界

工具结构检查、在线采集接线、设备 timing 与完整跨层归因分别验证。缺校准时保留分域视图与 unknown；不得伪造 device span。正式性能来自独立无插桩复测，诊断耗时不作为成绩。当前真机适配及收益未由本入口证明，实际证据关联运行记录与知识提交。


## 已执行案例

已有案例包含受边界约束的服务、Host、runtime 和 device 采集经验；缺少校准或覆盖证明时，应保持 partial，不能宣称完整跨层归因。
