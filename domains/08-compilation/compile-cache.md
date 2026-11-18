---
id: "opt-compile-cache"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-compilation", "opt-artifact-identity", "opt-warmup-cache", "opt-model-compilation"]
sources: ["https://github.com/hw-native-sys/pypto/blob/15b212fcb69fc5133a2b288fc2f07637653c1daa/docs/en/dev/10-jit-cache.md", "https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/jit-cache.md#configure-reuse", "https://github.com/hw-native-sys/pypto/blob/15b212fcb69fc5133a2b288fc2f07637653c1daa/docs/en/dev/08-artifact-identity.md#installation-inventories-and-missing-evidence"]
tags: ["compilation", "jit-cache", "artifact", "cold-start", "graph-reuse"]
---

# 可追溯编译缓存与复用层次


## before/after 与复用对象

改动前，每次进程启动重新生成源码和二进制，或者按可读目录名加载历史产物；改动后，以源、specialization、编译策略和工具链身份校验后复用。区分同进程 compiled-object 命中、跨进程 GENERATED、完整 READY 二进制，以及运行时的图/绑定准备：命中 JIT 不意味着没有后续加载、bind 和 workspace 成本，编译缓存也不等于任意新请求复用旧状态图。

## 支持检查与使能

先确定真正触发编译的是 JIT function、`ir.compile` 还是外部预编译 callable，检查 worker 继承的配置。[Persistent JIT Cache / Request flow、Configuration、Statistics and CLI](https://github.com/hw-native-sys/pypto/blob/15b212fcb69fc5133a2b288fc2f07637653c1daa/docs/en/dev/10-jit-cache.md) 规定 persistent cache 为 opt-in；可用 `PYPTO_CACHE=1`，单设 `PYPTO_CACHE_DIR` 不等于打开缓存，`RunConfig.cache_config` 完整替换进程默认，后者替换环境配置，字段不逐项合并。接入依赖的外部 kernel/helpers 要用受支持的源身份或 extra_source_paths，extra_fingerprint 不能掩盖缺失工具链证据。

保留一次冷启动与一个新进程热启动对照，记录 READY/GENERATED 命中和 generation/binary builds。`compile()` 不保证完整二进制，准备完整产物使用受支持的 warmup；命中 restored object 也不保证 `.program` 非空，需要 IR 的调试任务应明确选不复用路径。只读缓存 miss 可以私有编译，不能把 warmup 成功误报为共享缓存已发布。不同 rank/placement 未必同 key，不能以共享目录判断跨 rank 命中。

## 调节、验证与退出

把源提取、toolchain inventory、生成、二进制构建、加载和首次 dispatch 分开计时；热命中仍有身份检查，稳态 TPOT 一般不是缓存直接收益。验证改 kernel、配置、目标 backend、外部依赖后应 miss，非法/损坏/不可写入口应安全退私有构建；并发写者不能读半成品，运行进程工具链保持不变。缓存含可执行代码，应限制可信写者；清理前停止全部消费者，不能在线删除仍引用的对象或 lock。

## 来源冲突与证据范围

[Persistent JIT Cache / Request flow、Configuration、Statistics and CLI](https://github.com/hw-native-sys/pypto/blob/15b212fcb69fc5133a2b288fc2f07637653c1daa/docs/en/dev/10-jit-cache.md) 的固定版本明确 `PYPTO_PROG_BUILD_DIR` 只选私有 build/runtime 基目录，不强制 compile 或改变 identity；[Serving JIT Cache / Configure Reuse](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/jit-cache.md#configure-reuse) 则仍称此变量绕过缓存，两份固定文档存在冲突。缓存语义以实现所属 PyPTO 来源为依据，目标安装仍须用 `cache_stats()` 的 forced_rebuilds、bypasses、last_bypass_reason 核实；本卡不宣称两 pin 已验证兼容。[Artifact Identity / Installation inventories and missing evidence](https://github.com/hw-native-sys/pypto/blob/15b212fcb69fc5133a2b288fc2f07637653c1daa/docs/en/dev/08-artifact-identity.md#installation-inventories-and-missing-evidence) 支撑无法证明完整身份就不能用共同 UNKNOWN key 复用。性能收益待真实启动验证。
