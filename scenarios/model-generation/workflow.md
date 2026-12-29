# 模型与定制推理服务生成工作流

`task.mode: generate` 时进入本场景。先按 `TASK_INPUT` 实现并验证 PyPTO 整网，再接入定制推理服务。模型真机验证通过后进入服务生成。服务通过功能和状态验证后，依次完成性能、准确率、独立部署和报告。

每个阶段记录输入摘要、源码与运行环境、实际设备、命令、退出码、证据路径和当前结论。任务进度记入 `TASKS.md`，原始证据、测试驱动、候选制品和运行缓存保存在交付包外。

## 1. 冻结输入和验收口径

1. 核对 `TASK_INPUT` 各项配置以及外部 checkpoint 的配置、权重索引与全部分片、tokenizer、模型版本和量化布局。激活 `deployment.pypto_env_script` 指定的环境，记录实际加载的 PyPTO/Simpler/PTOAS/pto-isa/CANN版本及设备与 rank 映射。核对基线版本能运行目标模型、精度、拓扑、上下文和投机配置。按 rank 估算权重、KV 与其他状态、激活和临时缓冲的容量。设备阶段使用任务分配的设备，编译和 CPU 检查在设备执行前完成。[PyPTO 栈准备](../../skills/opt-pypto-serving/install-pypto-stack/SKILL.md)
2. 核对 `features.required`、`optional` 和 `disabled` 的一致性。`unified` 要求 `mixed-prefill-decode`，`separate` 对应分开的整网入口。TP、DP、EP 大于 1 时核对相应特性、模型结构和设备组。启用投机时核对目标模型支持的 method、真实 draft 权重、正数草稿 token 数和状态恢复要求。支持的公开采样参数读 `features.sampling`，把贪心、各参数及组合纳入用例。验证器的 seed 与公开逐请求 seed 分别记录。
3. 将 `model.execution_batch_sizes`、`max_model_len`、`max_num_seqs` 和 `max_num_batched_tokens` 写入执行合同。按真实 chat template 和 tokenizer 核对输入加输出长度、目标执行 B、并发、decode 与 verification 的 token 预算。将 `workload.performance_cases` 按每行指定的并发展开，将 `capacity_cases` 用于独立容量验证。
4. 冻结正式请求、输入输出长度、到达方式、缓存和预热、采样、并发、轮数、统计量、vLLM-Ascend 版本、`performance.max_slowdown` 和已填写的 SLO。同时冻结 AISBench 数据集配置、split、模板、评分口径和准确率门槛。发现输入冲突或资源不足时记录具体差距，按原合同保留未通过项。[性能验证](../../validation/performance/README.md) · [准确率验证](../../validation/accuracy/README.md)

## 2. 实现 PyPTO 整网并完成真机准入

1. 按 checkpoint 建立逐层组件和权重映射，说明各 rank 的分片与通信、位置和 mask、KV 及递归或卷积状态。为每个入口定义动态 B/R、请求到 token 行和状态槽的映射、结果行、有效长度、所有权和提交边界。按需研究外部引擎和 PyPTO 模型参考，在独立业务源码中实现目标模型。[模型架构知识](../../domains/model-specific/README.md) · [PyPTO 模型 ABI](../../domains/pypto-serving-design/model-integration/model-abi.md)
2. 在 `serving/model.py` 中实现整网和生产所需的辅助路径，在 `serving/weight.py` 中从外部 checkpoint 加载、变换并分发真实权重。整网入口使用 `@pl.jit`，L3 编排使用 `@pl.jit.host`，辅助计算按需使用 `@pl.jit.inline` 或 `@pl.jit.incore`。在 `serving/runtime.py` 接入 ModelRunner，单卡和多卡均由 PyPTO L3 `DistributedWorker` 注册和执行生产入口。用包外测试驱动直接调用生产路径，先完成同步前向、真实短中文及英文生成、状态续接和失败回收，保存 token ID、文本、结束原因与实际下发记录。异常时按需使用小算子或单层数值参考定位问题。Torch 参考属于包外诊断，生产执行使用 PyPTO。[编译与装载](../../domains/pypto-serving-design/model-integration/compile-and-load.md) · [DistributedWorker](../../domains/pypto-serving-design/runtime/distributed-worker.md) · [分层精度验证](../../domains/pypto-serving-design/model-validation/layered-precision-verification.md)
3. 为 `model.execution_batch_sizes` 的每档 B 留下真机证据。B 是单个 DP replica 在一次整网调用中处理的不同有效请求数量。分别记录 B、打包 token 行数 R、padding、HTTP 并发和实际驻留请求。逐档覆盖纯 prefill、纯 decode、不同长度和尾块、prefill 到 decode 的续接，以及 EOS、取消与槽位复用。`unified` 的 `model_fwd` 还要在各个 B > 1 档位展示同一次设备执行中不同请求的 prefill 与 decode 或 verification，核对 offset、position 和状态槽。`separate` 的 `prefill_fwd` 与 `decode_fwd` 分别覆盖各档，并验证状态交接。以相同请求的 B=1 执行为行为对照，检查多请求隔离。
4. 将动态 B/R 从 L3 HOST 参数贯通整网、辅助算子和 Runner。用不同 B/R 值在同一进程往返执行，记录真实 shape、编译次数、PTOAS 调用、缓存或产物身份和资源峰值。需要静态 bucket 时说明实际限制、选择条件和 padding 成本。TP 大于 1 时记录主干分片和通信，DP 大于 1 时验证副本隔离，输入要求 EP 时验证专家分片与交换。
5. 启用投机时用真实 drafter 验证 draft、verify、接受、拒绝、修正 token 和提交边界。回滚涵盖 KV、递归及卷积等实际使用的状态。贪心输出与同一实现关闭投机的路径对照，随机采样核对对应的验证概率语义。通过后交给服务阶段的产物包括模型实现、ABI、实际编译及注册身份、每档 B 的状态和短生成证据。

## 3. 生成定制推理服务并验证真实请求

1. 以通过验证的 ABI 接入服务。`api.py` 负责 HTTP、SSE、chat template 和指标路由，`engine.py` 负责请求生命周期、采样和增量输出，`schedule.py` 负责准入、连续批处理和每轮预算，`kv_cache.py` 负责分页 KV 和前缀复用，`distributed.py` 负责输入指定的并行策略，`runtime.py` 将调度决策映射为模型调用。[通用推理服务设计](../../domains/serving-system-design/README.md) · [PyPTO ModelRunner](../../domains/pypto-serving-design/model-integration/model-runner.md)
2. 用每项必需特性的触发用例检查实际行为。覆盖连续批处理的动态进出、分页 KV 分配和释放、重复前缀的真实命中、跨 chunk 或跨阶段状态续接、DP 副本路由、异步下发与完成次序、失败回收和缓冲复用。用同步路径核对异步输出和状态，用交错并发验证请求状态和采样 RNG 隔离。每项记录请求、实际 batch 和运行证据。[设备异步下发](../../domains/pypto-serving-design/runtime/async-dispatch.md)
3. 用动态 token 预算实现 chunked prefill。每轮先计入 decode 和投机验证的实际预算，再按剩余全局预算、请求剩余长度、可用容量和正数阈值分配 prefill。阈值 0 由预算决定，正数是单请求每轮额外上限。启动时校验阈值为不超过 `max_model_len` 的非负整数。用 0 和至少两个合法正数验证 CLI、调度、Runner 与真实模型行数一致，覆盖预算缩小、长短请求交错、prefix 命中与未命中、尾块、后续轮次推进及非法阈值拒绝。模型和预算允许时，证明实际有效 chunk 超过 16 token。用短 prompt 的整段和分块两条路径核对输出和状态。功能探针与正式性能矩阵分别记录。[Chunked prefill](../../domains/serving-system-design/serving/chunked-prefill.md) · [混合 Prefill 诊断](../../diagnostics/mixed-prefill.md)
4. 冻结 API 的请求与响应语义，验证普通与流式文本、增量 detokenize 边界、stop/EOS、usage、取消、非法参数和 `/metrics`；对 `chat-output-budget` 提交 `chat_output_budget_context` 用例，确认先检查真实上下文预算再应用服务输出 cap。按公开采样参数验证实际候选约束、组合与并发隔离，区分验证器 seed 和公开 seed。投机请求的输出与 usage 只计已提交 token，并记录接受率及 draft/verify 行为。
5. 提供可执行的唯一启动入口 `run.sh`，贯通 `--model-root`、`--devices`、`--tp`、`--dp`、`--max-model-len`、`--max-num-batched-tokens`、`--max-num-seqs`、`--long-prefill-token-threshold`、`--host`、`--port` 和 `--help`。TP、DP 同时公开验证器检查的长参数 `--tensor-parallel-size`、`--data-parallel-size`。输入配置 EP 时公开 `--expert-parallel-size`。启用投机时支持 `--num-speculative-tokens`，并提供关闭投机的诊断方式。核对指定设备、拓扑和容量参数同时生效。
6. 生成包外 `serving_manifest.yaml`，用 `./run.sh` 和实际启动 argv 指向待验收包，显式传 `--service-root` 和包外 `--manifest` 运行 Blueprint 验证器。通过 `--behavior-evidence` 提交定向真机用例与原始证据，记录实际分片、缓存命中、执行 batch、状态恢复等行为。需要查看事件提示时传包外 `--profile-trace`。[Serving 验证入口](../../validation/serving/README.md)

## 4. 固定负载测量与性能达标

1. 通过状态和短生成门禁后，用同一个客户端、权重、tokenizer、拓扑和冻结请求分别测 vLLM-Ascend 与生成的 PyPTO 服务。设备仅支持一套部署时串行运行。使用 `performance_sampling_index` 对应的正式采样组合，用 SSE 测 TTFT/TPOT。按输入使用相同 warmup、prefix cache 开关和公共前缀预热，记录实际命中、复用 token 与不同请求尾部。每点、每轮的正式请求数和预热数分别取自输入。[vLLM 测评客户端](../../skills/opt-pypto-serving/vllm-bench-perf/SKILL.md)
2. 正式采样前冻结候选的生产文件和运行栈。将双方的原始测量整理为包外性能结果，逐点核对每项必需 TTFT/TPOT 统计量。PyPTO 的延迟须小于等于 `performance.max_slowdown` 乘以同一负载点有效的 vLLM-Ascend 延迟，同时满足输入给出的绝对 SLO。保存原始请求与响应、样本数、失败、超时、ITL、吞吐、有效执行 batch、资源与缓存证据。每个负载点和统计量分别取重复轮次的中位数，再计算延迟比和最差值。容量用例单独核对。[性能结果格式](../../validation/performance/README.md)
3. 存在性能差距时，先采集有界端到端 serving trace 和各实际 rank 的 Simpler Host STRACE，关联请求、batch、调用和 rank。根据证据分别审查 Host/serving 与模型/kernel 路径，进入优化场景验证适用候选。每轮运行受影响的短生成、状态、容量和特性检查，再关闭插桩按原合同测 TTFT/TPOT。按失败原因继续验证或修复，记录候选采用、回退与剩余差距。性能门禁通过后才开始数据集评测。[Serving Profile 设计](../../domains/pypto-serving-design/profile/README.md) · [Serving 优化工作流](../serving-optimization/workflow.md)

## 5. 完整数据集准确率

1. 冻结性能已达标制品、runtime、数据集版本、测试 split、模板、few-shot、贪心设置、答案提取和评分。使用输入的 `accuracy.max_out_len`、`accuracy.client_concurrency` 和 `accuracy.score_threshold_percent` 执行完整 AISBench split。
2. 核对完整数据集的实际覆盖、有效分母、逐题结果、请求错误和截断状态。分数统一按百分制比较，保留原始预测与 summary。有效低分时可用 vLLM-Ascend 对相同数据集和评分口径做诊断。修复涉及生产路径后，先补相关状态、短生成和同合同性能验证，再重新执行完整 split。[AISBench 准确率评测](../../skills/opt-pypto-serving/ais-bench-eval/SKILL.md)

## 6. 独立交付与部署重放

按 `delivery.output_dir` 组装生产包。将 `deployment.served_model_name` 校验为安全的单级名称，作为下列目录名中的 `{model-name}`，并与包内 README 和 API 中的模型名一致。生产包严格采用以下白名单，不允许包含 `__pycache__/`、`.pyc` 或其他额外文件（`run.sh` 应通过 `PYTHONDONTWRITEBYTECODE=1` 或 `python -B` 避免运行期生成字节码）。

```text
pypto-serving-{model-name}/
├── README.md
├── pypto.pin
├── requirements.txt
├── run.sh
└── serving/
    ├── api.py
    ├── distributed.py
    ├── engine.py
    ├── kv_cache.py
    ├── model.py
    ├── runtime.py
    ├── schedule.py
    └── weight.py
```

1. `README.md` 记录模型规格、实测拓扑、执行 batch、上下文、驻留容量、token 与 chunk 预算，给出 `--long-prefill-token-threshold` 默认值、合法范围和启动示例，以及平台栈安装、Python 依赖安装、权重挂载、服务启动和请求命令。`pypto.pin` 只写实际验收的完整 PyPTO commit。`requirements.txt` 只列生产服务所需的其他 Python 包。PyPTO、Simpler、PTOAS 与 pto-isa 由目标环境提供，参考实现、AISBench 和性能工具在包外使用。
2. 以 `run.sh` 及实际配置追到 `runtime.py` 的编译、注册和 `DistributedWorker` 下发入口，结合 `model.py` 的 AST、动态注册映射和实际执行记录核查 JIT 分层与可达符号。生产文件仅保留已声明路径所用的逻辑。淘汰的候选、调试入口、权重、环境、wheel、编译缓存、测试、日志、manifest、摘要和报告全部置于包外。先清理再冻结源码与目录摘要，复验受影响的编译和行为。
3. 在无源码 checkout 的目录部署最终包，用匹配 `pypto.pin` 的运行栈、真实外部权重和分配设备，通过 `run.sh` 验证 ready、普通/流式/并发生成、所需执行 B、chunked prefill、混跑、投机、状态续接、停止与资源回收。核对实际导入路径、提交、源码摘要与运行时依赖。复审最终制品的完整性能和精度证据，来源不同或生产路径变化时重跑受影响的门禁。[交付和回归工作流](../delivery-regression/workflow.md)

## 7. 输出报告和验收结果

1. 服务特性、性能、完整准确率和独立部署均通过后，在包外运行交付检查，生成 `evidence/final/summary.json`，并据此编写 `reports/{model-name}-accuracy-performance.html`。[交付验证](../../validation/delivery/README.md)中文报告为可离线打开的单文件 HTML，列出最终源码、权重、运行栈、拓扑和容量，逐点列出 TTFT/TPOT、延迟比与门槛，记录完整 split 的分母及得分。补充优化候选、取舍、复现命令与原始证据位置。
2. 核对报告和摘要中的身份与最终包一致，按原始数据复算指标和通过结论。将服务包、报告和摘要的准确路径写入任务记录。未通过项保留实际状态、证据和恢复动作。
