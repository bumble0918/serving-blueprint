---
id: "opt-warmup-cache"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["opt-compile-cache", "opt-shape-buckets", "opt-artifact-identity", "opt-autoscaling"]
sources: ["https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/jit-cache.md", "https://github.com/hw-native-sys/pypto/blob/15b212fcb69fc5133a2b288fc2f07637653c1daa/docs/en/dev/10-jit-cache.md"]
tags: ["delivery", "warmup", "cold-start", "readiness"]
---

# 编译与执行预热、readiness 和冷／热路径分离


## 具体改动与适用

把“接受首请求后才发现缺编译变体或首次初始化”的路径，改为启动时准备有代表性的程序与必要执行资源，明确声明能服务的范围后再 ready。
预热减少冷请求抖动，但消耗启动时间/资源；它不是让冷启动成本消失。只做 steady-state benchmark 时要把这段单列。

## 支持检查与使能

分清编译产物 GENERATED、可加载二进制 READY、worker/设备初始化、缓存/allocator 填充和真正业务请求，完成一个不代表其余已经完成。
查看目标模型如何枚举 shape/token/并行变体、JIT cache 是否命中以及是否把真实执行作为初始化一部分。
没有安全 warmup API 时，可在隔离请求状态下运行合法合成输入；不得向外发布这些输出或污染可命中的用户 prefix。

## 具体步骤

1. 从实际负载选少量 bucket，覆盖 prefill/decode、有效 batch 档位、必要采样/投机与 topology，而非穷举所有尺寸。
2. 先做离线编译/二进制准备，再做确有必要的设备首次触达；若只需要编译，不为了“预热”隐含启动设备执行。
3. 执行型预热使用独立 state/KV/RNG，结束后验证释放与初始化；allocator/page pool 有意常驻的部分记入资源预算。
4. readiness 区分已支持范围和遇到新 shape 的 fallback；新变体后台准备需限流，不能同时阻塞所有已有请求。
5. 冷启动、热 cache 新进程、热 worker 稳态分别记录，编译/诊断开关不同的轨道不能混为同基线。

## 调节、验证与退出

按 bucket 命中、冷路径频率、启动预算和 HBM 增量选择预热集合；过多 variants 会增加编译时间、二进制/内存占用。
覆盖未预热 shape、同时启动副本、cache miss/损坏、编译失败以及模型升级，确认 ready 不先于必要资源可用。
测 ready 时间、首请求/首遇新 bucket 延迟、稳态 TTFT/ITL、驻留与启动失败；预热失败应保持 not-ready 或已定义 fallback，而非隐瞒异常。
若收益低于启动代价，缩小集合或保留惰性路径；不事后删除慢首请求来提高在线分数。

## 精确来源与版本冲突提示

- [Serving JIT Cache](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/jit-cache.md)：“Build and Lookup Behavior”区分 compile 与 READY，说明当前 worker 初始化与 JIT warmup 关系。
- [PyPTO Persistent JIT](https://github.com/hw-native-sys/pypto/blob/15b212fcb69fc5133a2b288fc2f07637653c1daa/docs/en/dev/10-jit-cache.md)：“Configuration”“Statistics and CLI”核查实际 cache 行为。
来源存在冲突：Serving JIT 文档称 PYPTO_PROG_BUILD_DIR 会旁路缓存，PyPTO 同快照的 Configuration 则明确它只选私有构建/运行基目录，不强制重编译也不改变持久缓存身份。以缓存所属仓的定义为依据，并核查实际调用选项与 cache_stats；不要据变量存在推断命中或旁路。
本轮不运行 warmup；上述为操作设计，不是启动收益报告。
