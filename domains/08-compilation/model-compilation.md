---
id: "opt-model-compilation"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-compilation", "opt-compile-cache", "opt-shape-buckets", "opt-region-boundary", "opt-operator-dispatch"]
sources: ["https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/model-integration.md#define-the-model-contract", "https://github.com/hw-native-sys/pypto/blob/15b212fcb69fc5133a2b288fc2f07637653c1daa/docs/en/user/execution/00-compile.md", "https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/model/common/runner/buffer_set.py", "https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/model/common/runner/l3_dispatch.py"]
tags: ["compilation", "pypto", "model-compilation", "runner", "abi"]
---

# PyPTO 模型编译与 Runner 接入


## 引入价值与具体改动

改动前，Host 逐算子/逐层组织、反复准备元数据与下发，或只有离线 kernel 可运行；改动后，把兼容模型片段编译成带明确参数契约的 callable，由 serving executor 编译、runner 绑定常驻权重/KV 和本步输入。目标是暴露跨算子调度/内存规划并降低控制成本；纯计算热点且下发已摊薄时可能没有收益。编译一个 lib 模型样例成功，既不说明 checkpoint 被正确映射，也不说明 HTTP runner 已接好。

## 检查实际支持与接入步骤

先冻结模型结构、权重格式、位置/缓存语义、并行放置与 PyPTO/runtime/backend 版本；分别记录事实 pin，不声明未实测的兼容组合。[Model Integration / Define the Model Contract](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/model-integration.md#define-the-model-contract) 给出 family detection→executor→runner→cache-group lowering 的接入链。按其顺序补模型识别与 unsupported 拒绝，验证 topology，再实现 executor 的 `_compile_model()`、`_create_runner()` 和 runner 的 `init_kv_cache()`、`run_prefill()`、`run_decode()`；终端 prefill 需要首 token 状态时补 `finalize_prefill()`。

从独立小片段开始：通过 `@pl.jit` 的 `compile(*sample_args, config=...)` 或 `ir.compile(program, ...)` 取得 CompiledProgram，检查参数顺序、读写方向、shape/dtype、输出索引与平台。compile options 不能误当 kernel 参数；`.lower()` 只产生 IR，`skip_ptoas` 只到生成代码，均不能称设备可运行。[Compiling / Concept、Mechanics、Edge Cases](https://github.com/hw-native-sys/pypto/blob/15b212fcb69fc5133a2b288fc2f07637653c1daa/docs/en/user/execution/00-compile.md) 记录新 API 使用 backend_type/execution_mode，页面中的 legacy platform 示例已标兼容路径；接入必须按目标安装核查。

将 scheduler-owned block IDs/partitions 转成 kernel block table/slot mapping；权重、cache、scratch 的归属和初始化顺序先明确，再优化缓存与异步。[resolve_l3_arg()、ordered_layer_args()](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/model/common/runner/buffer_set.py) 说明 L3 Host shared-memory 与参数顺序约束，[L3 dispatch 的 _run_l3()、_submit_l3()](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/model/common/runner/l3_dispatch.py) 区分同步释放和 pending handle 持有 transient uploads。不能以编译缓存替代这些运行时生命周期。

## 调节、验证与退出

先让一条 prefill→decode 正确，再分别调 region、动态有效区、bucket、JIT 持久化与 prepare/dispatch；记录编译阶段、冷启动、首次运行、模型稳态和用户延迟，避免只报告 pass 更快。验证独立模型 reference、weight key/order、padding、副作用、异步重用、取消和 cache 容量回报；静态/Host 测试通过之后，仍需指定 topology 的离线生成与 HTTP 验收，此卡没有执行这些工作。

unsupported shape/operator、编译失败或契约不一致时按接纳策略拒绝或路由已验证 executor；不能半途切换到不兼容 KV 布局。以上精确来源支撑接口与职责，目标新模型的移植、正确性和性能均保留为实际工程缺口。
