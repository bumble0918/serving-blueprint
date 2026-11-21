---
id: "ref-serving-benchmark-contract"
kind: "reference"
status: "complete"
evidence_level: "source-reviewed"
reviewed_on: "2026-11-21"
owner_role: "serving-optimization-maintainers"
related: ["wf-serving-benchmark", "diag-serving-benchmark", "val-serving-e2e"]
sources: ["https://github.com/SemiAnalysisAI/agentx-harness"]
tags: ["benchmark", "contract", "environment"]
---

# 阶段 1：合同与服务预检

本阶段只解决“测什么、在什么条件下测、工具能否发出请求”。不要在服务未通过预检时加载 Kernel、调度或 Runtime 优化卡。

## 任务输入

至少填写：

- 服务 URL、endpoint 类型、服务端模型名和认证方式；
- 模型/权重、tokenizer、服务源码/镜像、PyPTO/runtime/CANN/Torch 版本；
- P/D 部署模式：`pd-hybrid`（混合部署）或 `pd-disaggregated`（分离部署）；
- 芯片型号和数量、P/D 拓扑、TP/DP/EP/PP 等并行配置；
- 测评目标：高吞吐、低时延或全场景，以及目标指标、参考基线和资源预算；
- 允许的服务重启、缓存清理、profiler、正式时长、重复次数和产物目录。

缺少目标值时可以先做探索性测量，但结果必须标记为 `exploratory`，不能在验收阶段补写目标。

## 服务合同

冻结以下内容并写入任务记录：

| 类别 | 必须冻结 |
| --- | --- |
| 语义 | chat/completions 接口、模板、sampling、EOS、最大上下文、是否强制输出上限 |
| 负载 | 到达方式（open-loop 或 closed-loop）、并发、输入/输出联合分布、请求数/时长、突发方式 |
| 性能目标 | 每个输入/输出/batch 档位的目标指标、目标值或 vLLM-Ascend reference、允许差异和晋级条件 |
| 状态 | prefix/KV cache 冷热、warmup、cache bust、P/D 状态和重启边界 |
| 执行 | 目标执行 batch、客户端 concurrency、服务端 observed effective batch、有效行和 padding 记录方式 |
| 资源 | 部署模式、设备数量、拓扑、可用 CPU/内存、P/D 副本和芯片数分母 |
| 测量 | streaming、TTFT/ITL 口径、正式窗口、重复和 seed、超时、错误/取消处理 |
| 对照 | 代码提交、镜像、工具链、权重、数据集版本和 reference 身份 |

开放到达与封闭并发必须分开。后者会因请求完成更快而自动发起更多请求，不能与固定 request-rate 的结果混成同一负载。

### P/D 部署模式预检

在任何性能测试前确认服务是以下哪一种模式，并把证据写入身份清单：

| 模式 | 部署特征 | 性能分析重点 |
| --- | --- | --- |
| `pd-hybrid` | Prefill 和 Decode 在同一服务资源池或同一执行路径中协同运行 | 阶段间抢占、连续批处理、有效 batch、共享缓存/内存、Host 调度和设备空洞 |
| `pd-disaggregated` | Prefill 和 Decode 使用独立资源池，通过 handoff/传输交换请求状态 | P/D 两侧排队、传输时延和带宽、状态恢复、两侧容量平衡、链路错误和副本利用率 |

不能只根据启动脚本中的进程数量判断模式。应核对服务配置、P/D 资源池、传输组件和日志事件；无法确认时暂停正式测评并标记 `inconclusive`。

## 工具和服务预检

按 [AIPerf 实施说明](aiperf.md) 安装或定位 `aiperf`，然后只做以下检查：

1. `aiperf --help` 能运行，版本和源码提交已记录；
2. tokenizer 能加载，词表版本与服务模型匹配；
3. 对服务做一次最小非正式请求，确认 endpoint、模型名、认证、streaming 和 usage 字段；
4. 确认服务日志、设备监控和客户端 artifact 目录可写；
5. 记录服务启动时间、权重/JIT/编译是否已完成，以及是否需要重启清除缓存。

服务部署不由 AIPerf 自动完成。服务在另一台机器时，保存客户端与服务端的地址、时区、时钟同步和运行 ID。

## 预检产物

```text
task-contract.yaml       # 冻结的输入、目标、资源和测量规则
identity.txt             # 模型、权重、源码、镜像、工具链、设备、数据集版本
preflight.log            # 命令、退出状态、服务健康和最小请求结果
artifact-root/           # 后续每个场景的独立产物目录
```

只有身份、请求入口、tokenizer 和产物路径均可复核，才进入固定长度测评。预检不证明性能达标，也不替代正确性回归。
