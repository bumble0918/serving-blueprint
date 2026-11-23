---
id: "opt-hardware-memory"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-memory", "opt-hardware-pipeline", "opt-cube-tile-budget", "opt-physical-layout"]
sources: ["https://github.com/hw-native-sys/pypto/blob/15b212fcb69fc5133a2b288fc2f07637653c1daa/docs/en/dev/language/05-cache-policy.md", "https://github.com/hw-native-sys/simpler/blob/31f9e72ee6832cd198b77df18c1c305e7fd83676/docs/hardware/cache-coherency.md"]
tags: ["memory", "ascend", "cache", "coherency", "l2"]
---

# 昇腾存储层级、缓存策略与可见性

## 改动与适用

before 重复从 GM 读数据、一次性流量污染缓存，或把 busy 当作有效带宽；after 根据实际复用域安排片上驻留/布局，并仅对可证明只读流式负载试验缓存策略。适用于流量与 cache/片上容量证据指向访存；不适用于靠删同步掩盖错误，A2/A3/A5 的实现不能互推。

## 当前支持与能力核对

[GM Cache-Access Policy：作用域、coherency 与平台支持](https://github.com/hw-native-sys/pypto/blob/15b212fcb69fc5133a2b288fc2f07637653c1daa/docs/en/dev/language/05-cache-policy.md) 已给 pl.set_cache_policy(t, policy) 的作用域声明和 pl.load(..., cache=policy) 的单次读取入口。固定文档明确 a2a3 通过 uncached alias；无 alias 时不生效；其记录的 A5/PTOAS 路径接受声明但未产生同等 bypass。这个版本事实不是永久硬件结论，部署需核对实际 compiler/assembler/runtime pin。

## 引入与调节

先画权重、KV/state、中间值的读写和复用距离，按实际物理字节、live tile 与片上分配确认容量；不要拿逻辑 tensor 大小替代物理 padding。对读多次的热点优先减少物化/重复加载；对真正一次性且无并发 writer 的输入，单独试 DEFAULT/BYPASS，不全图默认 bypass。

scope 声明只放在文档允许的 InCore 对应作用域；slice 只是描述地址，不是设置 cache 的数据搬运操作。检查生成代码 policy、offset 与 runtime 传递链，确保声明实际到达设备。混用 cached 写与 bypass 读可能不一致，跨任务/rank/Host 的 writer 也属于作者义务，compiler 不会完整证明。

## 同步、验证与退出

可见性按 writer→reader 与平台协议处理，不能将 AICPU coherency 规则当作 AICore cache flush 规则；完成排序仍然必要。先用不改变输出的局部候选比较读取流量/时间与热点缓存保留，再测完整模型和服务。覆盖并发读写、跨迭代、复用页与冷/热状态；遇到陈旧值、未实际生效或带宽争用无收益，恢复 DEFAULT 与原屏障。

## 精确来源与缺口

固定 cache-policy 文档支撑具体 API 和平台边界；[Cache coherency：按写者/读者和平台区分协议](https://github.com/hw-native-sys/simpler/blob/31f9e72ee6832cd198b77df18c1c305e7fd83676/docs/hardware/cache-coherency.md) 支撑交接可见性，不作为通用删 flush 建议。目标 SKU 的容量、PMU 事件、物理 layout 与最佳策略仍需逐平台材料/实测，本文不给硬件常数或服务收益承诺。
