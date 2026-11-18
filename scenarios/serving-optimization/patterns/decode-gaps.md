---
id: "scn-decode-gaps"
kind: "scenario"
status: "complete"
evidence_level: "source-reviewed"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["chain-decode-pipeline", "diag-decode-idle", "opt-host-device-overlap", "impl-async-dispatch", "diag-state-maintenance"]
sources: ["references/source-registry.md#src-serving", "references/source-registry.md#src-pypto", "references/source-registry.md#src-simpler"]
tags: []
---

# Decode 步间气泡

## 输入场景

服务已能正确执行，存在足够 ready decode 请求。相邻设备图之间仍有间隙，可能来自 Host 准备、状态维护、采样、结果发布或准入。
固定模型/权重、实际 batch、有效行、上下文、sampling/EOS、prefix、到达方式、设备拓扑和版本。
队列为空、工具等待或客户端背压导致的设备闲置不是本链路要消除的执行气泡。

## 目标与对照

在质量、资源和尾延迟约束内提高 SLO goodput 或降低 ITL；同时记录 TTFT，防止 decode 获益而 prefill 饥饿。
对照至少有稳定满 batch、真实长短混合、自然 EOS 和取消/复用；性能主负载与正确性压力负载分别声明。
客户端并发、active 数和一次模型执行 B 是不同变量，不能互相替代。

## 使用路径

完整链路 → 诊断 →
优化卡 → 异步实施。
如果间隙实际由大状态搬迁引起，转到 状态链路；如果设备内空洞，转关键路径与 kernel 指导。

## 当前证据

接口与历史案例已审阅；本库没有运行这个场景。模板中的目标配置和阈值须由具体任务合同补齐。
