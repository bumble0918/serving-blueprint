# 已有模型适配工作流

当目标模型已有经过优化的 PyPTO 实现（可含最小 serving 入口）且需要交付完整的端到端推理服务包时，进入本场景。工作流依次完成软件栈准备、复用模型并实现服务层、服务合同与真机生成正确性验证、离线报告输出四个阶段。

每个阶段记录输入摘要、源码与运行环境版本、实际设备、命令、退出码、证据路径和结论。原始证据、manifest、测试驱动、编译缓存和报告全部保存在交付包外。

## 1. 检查或安装 CANN 与 PyPTO 软件栈

1. **检查或安装 CANN**：读取 `TASK_INPUT` 中的 `environment.cann_version` 与 `environment.cann_install_path`。检查主机架构与芯片类型（`uname -m`、`npu-smi info`），核对已有 CANN Toolkit、Ops、NNAL 版本信息与激活路径是否与声明版本完全一致；缺失或版本不匹配时按指定前缀安装并完成激活验证。确保运行期 `ASCEND_HOME_PATH` 与 Simpler 链接的 CANN 版本一致。[CANN 安装与核验](../../skills/opt-pypto-serving/install-cann/SKILL.md)
2. **安装并核验 PyPTO 软件栈**：通过 `deployment.pypto_env_script` 激活目标 Python 环境，确认 `python` 与 `python -m pip` 指向该环境。按 `environment.pypto_source_root`、`environment.pypto_revision` 与 `environment.pto_isa_root`（以及 `pypto_source_root` 内固定的 PTOAS 版本）安装并核验精确版本的 `pypto`、`simpler` 和 `ptoas` wheel。验证 `pypto`、`simpler`、`ptoas` 的实际 import 路径、完整 commit SHA、Python/CANN 版本与授权设备映射，将环境核验回执保存到包外证据目录。[PyPTO 软件栈准备](../../skills/opt-pypto-serving/install-pypto-stack/SKILL.md)

## 2. 审计已有 PyPTO 模型并实现服务层

1. **审计外部权重与已有 PyPTO 模型**：核对 `model.model_root` 下的配置、全部分片、tokenizer 与量化布局；审计 `existing_model.source_root` 并核对 `existing_model.source_revision`，识别其中的 PyPTO 模型主体与已有最小 serving 代码（如有）。记录已有优化 PyPTO 模型的入口（`separate` 对应 `prefill_fwd`/`decode_fwd`，`unified` 对应 `model_fwd`）、编译 ABI、常驻权重与缓存/状态池布局（KV、滑窗、压缩/索引、递归/卷积、条件嵌入、草稿状态等）、并行拓扑（TP/DP/EP）、采样输出形式（`sampled_ids` 或 logits）及 `pypto.pin`。[PyPTO 模型 ABI](../../domains/pypto-serving-design/model-integration/model-abi.md) · [现有模型接入模式](../../domains/pypto-serving-design/model-integration/reference-integrations.md) · [模型架构知识](../../domains/model-specific/README.md)
2. **直接复用已有 PyPTO 模型并组装严格 12 文件生产包**：在 `delivery.output_dir`（目录名必须为 `pypto-serving-{deployment.served_model_name}`）严格按下列白名单组装生产包，不允许包含 `__pycache__/`、`.pyc` 或任何额外文件（`run.sh` 应通过 `PYTHONDONTWRITEBYTECODE=1` 或 `python -B` 禁止写入字节码）：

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

3. **复用模型主体与执行路径**：直接复用 `existing_model.source_root` 中已验证的 PyPTO 模型算子、图编排、权重加载、缓存布局与分布式通信代码并整理到 `serving/{model,weight,kv_cache,distributed,runtime}.py`，通过 L3 `DistributedWorker` 注册、编译/复用缓存与执行，不重写已有优化算子或数值逻辑；剔除包内的测试驱动、离线 golden harness、日志、manifest、编译缓存与调试探针。[编译与装载](../../domains/pypto-serving-design/model-integration/compile-and-load.md) · [DistributedWorker](../../domains/pypto-serving-design/runtime/distributed-worker.md) · [PyPTO ModelRunner](../../domains/pypto-serving-design/model-integration/model-runner.md)
4. **按 `input_spec.yaml` 实现完整服务控制面**：在 `serving/{schedule,engine,api}.py`、`run.sh`、`README.md`、`pypto.pin`、`requirements.txt` 补齐全部声明特性：
   - **调度与缓存**：连续批处理覆盖全部 `model.execution_batch_sizes` 档位 `B`（每 DP 副本真实并发请求数）与 `deployment.max_num_seqs`；用动态 token 预算实现 chunked prefill（先预留 decode 预算，再按剩余 `max_num_batched_tokens` 与 `--long-prefill-token-threshold` 分配 prefill，阈值 `0` 由预算决定，正数限制单请求每轮上限，启动校验非法值并拒绝）；按需支持分页 KV 与 prefix cache、异步下发与缓冲复用。[通用推理服务设计](../../domains/serving-system-design/README.md) · [Chunked prefill](../../domains/serving-system-design/serving/chunked-prefill.md) · [设备异步下发](../../domains/pypto-serving-design/runtime/async-dispatch.md)
   - **API、采样与可观测性**：支持 `max_tokens` 至 `max_model_len`、公开采样参数（`features.sampling`，`temperature == 0` 保留设备端 greedy 快速路径）、增量 UTF-8 detokenize、stop/EOS/取消/错误回收与平滑退出；验证 `chat-output-budget` 的 `chat_output_budget_context` 用例，先检查真实上下文预算，再应用服务输出 cap；提供 `/health`、`/v1/models`、`/v1/chat/completions`（普通与 SSE 流式）、`/v1/completions`、Prometheus 文本格式 `/metrics`（包含 `running`、`waiting`、`prompt_tokens`、`generation_tokens`、`ttft`、`itl`、`tpot`、`e2e` 八个指标族并随请求增长），以及按需支持的 `--profile`/`--profile-output`、`/start_profile`、`/stop_profile`。[Serving Profile 设计](../../domains/pypto-serving-design/profile/README.md)
   - **启动入口与元信息**：`run.sh` 可执行并贯通 `--model-root`、`--devices`、`--host`、`--port`、`--max-model-len`、`--max-num-batched-tokens`、`--max-num-seqs`、`--long-prefill-token-threshold`、`--tensor-parallel-size`/`--tp`、`--data-parallel-size`/`--dp`、`--expert-parallel-size`/`--ep`、`--help`（启用投机时增加 `--num-speculative-tokens`）。`pypto.pin` 写入阶段 1 核验的 40 位完整 PyPTO commit；`requirements.txt` 仅列出服务运行依赖，不含 `pypto`、`simpler`、`ptoas`、`pto-isa`、`pypto-lib`、`pypto-serving`、`vllm`、`vllm-ascend` 或本地路径依赖；`README.md` 记录模型规格、拓扑、参数范围、环境依赖与启停命令。

## 3. 验证服务合同与生成正确性

1. **离线与包结构检查**：检查 `delivery.output_dir` 严格满足 12 文件白名单、无符号链接、无包内缓存/测试/权重/日志，`run.sh` 可执行、`pypto.pin` 与阶段 1 一致、`requirements.txt` 合规；在包外运行权重审计与调度/分页/staging 单元测试。
2. **真机生成正确性与状态验证**：在授权设备与指定拓扑（DP/TP/EP）上启动服务并逐项验证：
   - `/health` 与 `/v1/models` 正常响应；`correctness.prompts_languages` 覆盖中英文普通与 SSE 流式生成，检查文本完整性、`finish_reason`、`usage` 与终止帧。
   - **Greedy 与模型基线对照**：对比服务端 greedy 输出与 `existing_model.source_root` 原有离线推理路径的一致性；如出现分歧，按分层精度方法定位问题（确认是服务层输入/模板/状态适配问题还是模型问题），修正后复验。[分层精度验证](../../domains/pypto-serving-design/model-validation/layered-precision-verification.md) · [精度与状态诊断](../../diagnostics/accuracy-state.md)
   - **采样与并发特性**：覆盖 `correctness.sampling_cases` 的采样参数组合与并发 RNG 隔离；逐档覆盖 `model.execution_batch_sizes` 的真实执行 batch `B`（纯 prefill、纯 decode、变长与尾块、prefill 到 decode 状态续接、相对 `B=1` 的多请求隔离）；按 `correctness.chunk_thresholds_to_verify` 验证 `0` 与多个正阈值及非法阈值拒绝；验证 EOS、stop、客户端取消、槽位回收与复用（及启用时的 prefix cache / speculative rollback）。
3. **Blueprint Serving 合同验证与隔离复验**：在包外生成 `serving_manifest.yaml` 与 `--behavior-evidence`，运行 `python -m validation.serving.run_serving_validation`（确保 `scope == "runtime"`、`status == "passed"`，CLI、HTTP、SSE、Prometheus `/metrics` 指标族与探针增量、所有 `features.required` 行为证据均通过）。在无 `.git` 的独立目录复制最终包，验证 `./run.sh` 独立启动、请求、并发、停止与设备 HBM 释放，确认运行期不依赖源仓、Blueprint 或外部参考包。[Serving 特性验证](../../validation/serving/README.md) · [制品身份计算](../../validation/delivery/README.md)

## 4. 输出报告与验收摘要

1. **生成包外结构化摘要**：在包外写入 `evidence/final/adaption-summary.json`，统一记录 `identity`（`spec_sha256`、`package_sha256`、`pypto_revision`）、阶段 1 的 CANN/Python/PyPTO/Simpler/PTOAS/PTO-ISA 版本与来源、`existing_model` 源码提交与复用映射、12 文件白名单检查、`serving-validation.json` 结论、真机生成与多 B/状态正确性证据及所有原始证据文件的路径与 SHA-256。
2. **渲染离线中文 HTML 报告**：按 `delivery.report_path`（默认 `reports/{served_model_name}-adaption-report.html`）生成可离线打开的单文件中文 HTML 报告，至少包含：
   - **环境与软件栈**：主机架构、设备拓扑、CANN（Toolkit/Ops/NNAL）版本与路径、Python 环境及 PyPTO/Simpler/PTOAS/PTO-ISA 版本与 commit。
   - **源码与交付包身份**：`existing_model` 源仓与提交、最终 `pypto-serving-{served_model_name}` 包摘要（`package_sha256`）、12 文件白名单及模块复用映射。
   - **Serving 合同检查结果**：CLI 参数、`/health`、`/v1/models`、普通与 SSE `/v1/chat/completions`、Prometheus `/metrics` 指标族与增量、所有 `features.required` 行为证据与隔离启动结论。
   - **真机生成正确性结果**：中英文生成样例、greedy 对照、采样参数用例、各 `execution_batch_sizes` 档位与 chunk 阈值实测结果、取消与槽位回收结论。
   - **复现命令、已知局限与外部证据清单**：给出完整启动/验证命令、未通过项或限制说明（如有）及原始证据路径。
3. **记录反馈**：在 `feedback/` 记录本次适配尝试与最终结论，核对报告与摘要中的身份与最终交付包完全一致。[反馈记录约定](../../feedback/agent-workflow.md)
