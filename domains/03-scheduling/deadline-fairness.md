---
id: "opt-deadline-fairness"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-scheduling", "opt-continuous-batching", "opt-fault-recovery", "opt-job-critical-path"]
sources: ["https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/serving/sched/scheduler.py"]
tags: ["scheduling", "deadline-fairness"]
---

# Deadline、公平与过载下的有效调度

## 改动与适用

before 追求平均吞吐，短/长请求或某租户持续超 SLO；after 依据请求剩余预算与实际成本分配有限服务份额，过载时明确拒绝而非无限排队。适用于开放到达、多租户和混合长度；不满足容量约束时改变优先级不能创造算力，先核查[准入](cost-admission.md)。

## 支持状态

固定 scheduler 已有等待/运行队列和分组 P/D 轮换，抢占牺牲者基于 arrival_time；材料没有证明实现 deadline 或租户公平调度。已有外部网关策略时先核对 engine 是否覆盖它；无实现时添加请求/租户标识、arrival/deadline、服务用量和可观察拒绝原因，再改变选取策略，不把 priority 字段名称当完整能力。

## 使能与调节

先保留 FCFS reference，记录排队、首 token 和 decode 间隔预算。候选可以是带 aging 的优先级、按租户额度分配 token/time 份额，或保护已有 decode 的轮换；只选有限方案，不同时引入不可解释的启发式。成本按实际 prefill/context/decode 档位估计，长 token 不必等价于短 token。

准入前限制每租户待处理成本和重试预算；到期任务按合同取消/拒绝并统计，不能删除超时样本。老请求的 minimum progress 和最大等待要显式约束；严格 deadline 调度还需估剩余工作与误差，预测不可靠时退回保守公平策略。Agent job 的多个分支需要共享 job 配额，避免多开分支获得更多份额。

## 验证与退出

在突发、持续过载、长短混合、租户比例倾斜和工具返回集中到达下重放。报告各类别 TTFT/ITL/完成分布、最老队列年龄、SLO goodput、拒绝与饥饿，不以总体平均掩盖某组退化。正确性检查无重复调度、取消只影响所属请求、优先级变化不破坏在途映射。若不公平、误拒或调度 CPU 成本越界，恢复 FCFS/原轮换并保留有效准入。

## 精确来源与缺口

[scheduler.py：SchedulerConfig 与 Scheduler](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/serving/sched/scheduler.py) 的 _grouped_cache_phase 与 _preempt_lowest_priority 支撑现有轮换/牺牲者选择，不支撑已实现 deadline 的主张。具体策略、SLO 合同与租户资源分配仍是待实现/评估项。
