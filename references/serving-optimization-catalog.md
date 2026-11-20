# PyPTO Serving 优化方法目录

本目录按服务系统设计、环境、benchmark、评测、profiling、状态和交付阶段组织方法索引。它是选择路径的索引，具体任务仍需读取场景、诊断、领域卡和实现指导，并使用当前安装版本的真实接口。

## 总体流程

```text
冻结服务合同
→ 核验 PyPTO 全栈和源码身份
→ 建立正确性与性能 baseline
→ 用端到端 trace 定位层次
→ 选择服务、runtime、通信或 kernel 机制
→ 隔离候选并做状态/正确性回归
→ 用原始请求合同做干净 A/B
→ 验收、交付、记录反馈
```

服务合同至少包含模型和权重身份、tokenizer、请求 API、普通与 SSE 输出、sampling、EOS、停止和取消、并发或到达率、输入输出长度、prefix 策略、chunk 策略、执行 batch、TP/DP/EP/CP、设备、内存、软件栈、指标定义和验收门槛。HTTP 并发、active request 数、单次模型执行 B、verification 行、DP replica 和编译 bucket 分开记录。

## 服务系统设计

### 合同和执行入口

- 统一入口必须覆盖纯 prefill、纯 decode 和合同要求的 mixed prefill/decode。两个完整网络依次执行不能构成统一混合执行。
- 分离入口分别验证 prefill 和 decode，并记录跨入口的状态 ABI。
- 启动时拒绝不支持的模型、拓扑、长度、sampling、batch 和 speculative 配置。
- 真实权重分片、设备加载、PyPTO 整网编译、runtime dispatch、请求队列、每请求状态、tokenization、sampling、HTTP 和 SSE 必须落在可追踪的生产路径上。
- 不用健康检查、HTTP 200、配置开关或启动日志冒充真实生成和真实特性执行。

### 连续 batching、chunked prefill 和 prefix

- 连续 batching 需要在 decode 之间加入新请求并回收完成请求，验证位置、mask、KV/递归状态、停止和容量。
- chunked prefill 需要把外部阈值传播到调度和实际执行，区分单请求上限、全局 token 预算和 kernel tile。覆盖预算充足、预算不足、长短混合、尾块、跨轮公平和状态续接。
- prefix cache 的 key 绑定 checkpoint、config、token、template、位置规则、精度和完整状态 ABI。只缓存已提交前缀，回收时保护 live request 的引用。
- cache 命中要用实际 `cached_tokens`、复用 token 和容量/淘汰证据确认。打开开关不等于发生命中。

### 状态、投机和 device sampling

- KV、DeltaNet/SSM、卷积和其他递归状态分别记录长度、布局、所有权、generation、提交点和回滚协议。
- speculative decoding 必须使用真实 drafter、verification、接受、拒绝、替换、EOS、取消和状态恢复。只截断 KV length 不能证明递归或卷积状态已恢复。
- 设备到 Host 的 hidden/logit 回传建立 producer、transfer、consumer 台账。只回传真实消费者需要的 token、accepted count、EOS 和小型调度数据，不能机械截断可能被 prefix、draft 或 recovery 使用的状态。

### 异步调度、通信域和 NZ weight

- 每个在途 batch 明确 `prepare → submit → complete/reclaim`，缓存、tensor、请求和通信句柄必须等完成及取消处理后再复用。
- 通信域常驻不等于 payload 和 signal 常驻。关闭完整 reset 前必须证明初始初始化、每个有效行和尾部的覆盖、signal retirement、epoch、跨 rank 顺序以及失败后隔离和重建。
- NZ weight 需要验证硬件、dtype、矩阵操作、shard、transpose、padding、物理 layout、ABI 和实际设备消费。CPU pack 成功或 enum 存在不证明 device 支持。

## 性能与环境适配

### PyPTO 全栈

先读取任务固定的 PyPTO、Simpler、PTOAS、PTO-ISA、CANN、Python、硬件和拓扑版本。通过实际 import origin、包版本、源码 revision、wheel digest 和启动检查验证身份。版本或环境失败时保留在准备门禁，不用替换到最新版本来绕过问题。

### vLLM benchmark

`vllm bench serve` 用于对正在运行的 OpenAI-compatible endpoint 测量 TTFT、TPOT、ITL、请求吞吐和 token 吞吐。`throughput` 与 `latency` 启动离线 vLLM engine，不能用来代表 PyPTO endpoint。冻结 model、tokenizer、endpoint、prompt/output 长度、请求数、到达率、并发、sampling、prefix 和 MTP。

`random` 数据集适合控制输入输出长度。`request-rate=inf` 适合最大吞吐压力，有限 request rate 适合到达率实验。正式比较保留成功/失败请求、实际 token 数、p50/p99、warmup、结果文件和客户端版本。诊断 profiling 与 clean benchmark 分开。

### AISBench

AISBench 只负责对 endpoint 发请求和评分。安装和配置固定 AISBench revision、Python、API/extra dependencies、model config、dataset config、split、template、few-shot、sampling、输出预算、重试和阈值。

评测前验证真实 `/v1/models` 和 `/v1/chat/completions` 请求。运行时检查 prediction 数、连接错误、输出截断、有效 denominator、raw gold/prediction pair 和最终 summary。子集只能证明子集结果，完整数据集仍按任务合同执行。0 分、全是短横线和空 summary 要分别诊断服务输出、答案提取和评分器。

## 端到端 profiling

服务级性能问题先关联 `request_id → batch_id → invocation_id → rank/device/task`。采集请求到达、排队、准入、batch 组成、prefill/decode/mixed、bind、H2D、submit、completion、D2H、sampling、detokenization、SSE send、回收和每个 rank 的 native host run。

默认交付是 serving/client 与每个 rank 的 Simpler Host STRACE 在同一 host monotonic 时钟上的泳道。Host wrapper 包含 device wait，不能当纯 device compute。device counter、whole-graph、kernel/PMU 和 simulator 需要单独的时钟、invocation、rank、epoch 和 collector 证据。

显式 serving profile 必须来自服务的 bounded profile 接口。`/metrics`、access log、请求时间戳和事后估算不能替代 scheduler、worker、runtime 和 request spans。Host STRACE 采集期间关闭 device STRACE，保留原始文件、rank mapping、PID/TID、窗口、丢失计数和清理结果。

## 从 trace 选择候选

| 观察 | 先检查 | 候选方向 |
| --- | --- | --- |
| 请求排队长 | 准入、容量、公平和真实在途工作 | batch、backpressure、capacity |
| prefill 次数过多 | 有效 chunk、padding、提交次数和状态边界 | prefill budget、chunk、整网执行 |
| mixed step 拖慢 decode | P/D 组成、MTP、输出完成和状态 | stage-aware scheduling、batch、kernel |
| decode 间隙 | prepare、sampling、reclaim、提交和 ready gap | async scheduling、Host/Device overlap |
| device 运行长 | task 关键路径、搬运、pipe、资源和依赖 | kernel 方法目录 |
| 多 rank 不平衡 | 每 rank 有效工作、启动偏移、通信和最大值统计 | rank mapping、通信、负载均衡 |

局部 stage 降低不等于 TTFT/TPOT 改善。完整请求、host call、device entry、kernel union 和 task sum 使用不同统计口径，不能相减或相加推导收益。

## 关联资料

- 场景和诊断优先读取 `scenarios/serving-optimization/`、`diagnostics/` 和 `domains/03-scheduling/`、`domains/04-runtime/`、`domains/05-memory/`、`domains/06-state/`。
- 服务验收读取 `workflows/model-serving-lifecycle.md` 和 `workflows/baseline-acceptance.md`。
- trace 格式和比较记录读取 [测量与 profiling 合同](measurement-and-profiling.md)。
- 需要 operator 级变化时转到 [Kernel 优化方法目录](kernel-optimization-catalog.md)。
