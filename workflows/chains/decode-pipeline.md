---
id: "chain-decode-pipeline"
kind: "chain"
status: "complete"
evidence_level: "source-reviewed"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["scn-decode-gaps", "diag-decode-idle", "opt-host-device-overlap", "impl-async-dispatch", "wf-baseline-acceptance", "wf-device-plan", "exp-qwen-report"]
sources: ["references/source-registry.md#src-pypto", "references/source-registry.md#src-simpler", "references/source-registry.md#src-serving", "references/source-registry.md#src-qwen-report"]
tags: ["chain", "decode", "runtime"]
---

# 完整链路 A：Decode 气泡到 Runtime 流水

## 范围与当前完成状态

覆盖场景、诊断、候选、实施、验证、否决与知识回写。内容和静态关联完整；没有本库设备执行或速度承诺。

## 路由

| 阶段 | 入口 | 产物 / 退出条件 |
| --- | --- | --- |
| 输入 | decode 场景 | 固定负载、实际 B、质量、SLO、资源、版本 |
| 基线 | [冻结规程](../baseline-acceptance.md) | 可重放 reference、原始样本与有效请求集合 |
| 诊断 | [步间时间线](../../diagnostics/decode-idle.md) | 暴露气泡、原因、反证与可重叠工作 |
| 选择 | [Host/Device 重叠](../../domains/04-runtime/host-device-overlap.md) | 一个有限候选，预期隐藏时间与代价 |
| 前提检查 | [提交限制](../../domains/04-runtime/host-device-overlap.md) | 核查接口、admission、诊断退化和在途容量 |
| 实施 | [异步接线](../../implementations/runtime-simpler/async-dispatch.md) | 明确输入/输出/state lease 所有权与错误处理 |
| 验证 | 正式设备验证计划 | 正确性、重叠证据、干净 E2E 和独立服务复验 |
| 回写 | [维护流程](../knowledge-update.md) | 接受/拒绝、适用范围、失败与复查条件 |

## 实验顺序

先保留同步 reference。A 只将一次运行改为 submit→独立 Host 准备→result；B 再引入独立 metadata snapshot；C 才考虑推迟非关键回收。
首轮不默认增加设备并发，不依赖未来 token 提前执行 decode。若诊断显示大状态维护，转 [链路 B](state-churn.md)；若设备内空洞，使用已有 critical-path 和 kernel 方法。

## 局部验证与服务验收

每次候选保持数值与请求语义合同。覆盖 EOS、取消幸存者、复用、超时、错误、重复等待、排队上限和停止清理。
同 worker 配对或冻结合同指定的方法筛选，诊断数据与正式性能分离；独立部署确认源码/二进制身份与相同负载。
汇报气泡、prepare/submit/result/reclaim、设备 wall、ITL、TTFT、goodput、Host CPU、HBM 和错误。
统计量、重复次数、噪声判据和回退门槛由实际任务在看候选结果前冻结，不能照搬历史 3% 或 fastest-rank 规则。

## 接受、拒绝与不确定

只有质量/状态/资源/SLO 通过且目标服务收益可信才接受。gap 缩短但 E2E 无收益，记录局部结果并拒绝晋级。
样本不足或来源不匹配时为未决；timeout/设备故障不写成算法失败。保留同步 fallback，暂停准入后排空 in-flight 再回退。

## 方法设计与设备验证的边界

当前检查了正文、引用、ID、示例 Python AST、计划结构和接口源码摘要；未导入 PyPTO 或运行服务。
真机执行未完成，不能将本链路标记为 device-validated。历史 Qwen 案例 只提供诊断依据。
