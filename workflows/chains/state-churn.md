---
id: "chain-state-churn"
kind: "chain"
status: "complete"
evidence_level: "source-reviewed"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["scn-batch-churn", "diag-state-maintenance", "opt-stable-state-slots", "impl-state-layout", "wf-device-plan", "exp-qwen-report"]
sources: ["references/source-registry.md#src-qwen-report", "references/source-registry.md#src-serving", "references/source-registry.md#src-playground"]
tags: ["chain", "state", "batch-churn"]
---

# 完整链路 B：请求进出到稳定状态槽位

## 范围与证据

从 churn 引发的维护成本出发，贯通调度、状态生命周期、Runtime 完成与模型 kernel 寻址。
本链路不假定当前实现仍通过 CPU 搬状态，也不声称稳定 state slot 已取得 Qwen 报告中的收益。

## 路由

| 阶段 | 入口 | 必要产物 |
| --- | --- | --- |
| 场景 | 大状态 churn | 状态清单、字节、请求 trace、长度/取消分布 |
| 基线 | [冻结规程](../baseline-acceptance.md) | 当前设备重排实现与真实模型 ABI，而非更老 CPU 路径 |
| 诊断 | [维护归因](../../diagnostics/state-maintenance.md) | 拷贝/清零/等待分解，是否仅为 row 紧凑而搬运 |
| 选择 | [稳定槽位卡](../../domains/06-state/stable-state-slots.md) | 省去字节与间接访问/容量成本模型 |
| 前提检查 | [状态寻址](../../implementations/model-specific/state-layout.md) | 所有读写 kernel 的映射覆盖表 |
| 实施 | [映射 ABI](../../implementations/model-specific/state-layout.md) | identity map → 置换 → 生命周期迁移 |
| 验证 | 正式设备验证计划 | 稳态/高 churn、状态隔离、真实路径、资源与 E2E |
| 回写 | [知识流程](../knowledge-update.md) | 场景边界、稳态退化、fallback 与失效条件 |

## 隔离候选顺序

A：仅记录当前维护字节与时间，不改算法。B：加入 identity mapping 验证 ABI。C：非 identity + 稳定 slot，去掉纯 compaction 复制。
清零策略、prefix 缓存、异步下发和 batch 算法保持不变；独立证明后再组合。若要改精度或递推顺序，另立合同，不能夹带进入此候选。

## 验证义务

数值/状态：固定输入、跨 chunk、连续 decode、交换/循环映射、有效与未激活区、不同输出长度。
生命周期：取消但在途、generation 过期完成、重复释放、容量耗尽、异常隔离、slot 初始化完成可见。
执行事实：actual kernel ABI 和生成访问使用 row→slot；不能只看 Host 自报 slot ID。
性能：稳定满 batch 与高 churn 都测维护字节/时间、ITL、TTFT、goodput、设备图及内存峰值；必要时比较额外 metadata 上传。

## 接受与拒绝

质量和状态隔离是硬门槛。高 churn 获益但稳态退化时，按事前声明的覆盖与目标决定是否只保留专用路径；不能事后删掉失败场景。
对当前设备 gather/scatter reference 没有可信服务收益，则保留原路径，不能用旧 CPU baseline 放大收益。
清理不确定则隔离 lease，不强制回池；恢复 reference 前排空所有旧映射运行。

## 当前状态

内容与静态检查完成，device-validated 未开始。历史 Qwen 报告 的状态维护收益与本候选严格分开。
