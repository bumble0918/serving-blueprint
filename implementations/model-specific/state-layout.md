---
id: "impl-state-layout"
kind: "implementation"
status: "complete"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["chain-state-churn", "opt-stable-state-slots", "impl-async-dispatch", "wf-device-plan"]
sources: ["references/source-registry.md#src-qwen-report", "references/source-registry.md#src-serving", "references/source-registry.md#src-playground"]
tags: ["state", "abi", "slot", "generation", "pypto"]
---

# 状态映射 ABI 与安全槽位生命周期

## 适用边界

适用于持有递推/卷积等大请求状态的模型。这里设计一个模型 adapter 合同，不声称 PyPTO 或 Simpler 提供名为 state-slot 的公共接口。
模型 state layout、dtype、层/组索引和 token frontier 来自真实模型；不能套用 Qwen 报告常数。

## 最小 ABI

| 字段 | 内容与约束 |
| --- | --- |
| request identity | 业务请求 ID，与逻辑 row 分开 |
| state lease | slot 与 generation，整个租约不可变 |
| step map | 该步 logical row→slot 的独立快照，带有效行数 |
| state tensors | 每层递推/卷积存储、physical stride、dtype、容量 |
| KV addressing | 本请求独立的页表/长度，不由 state slot 自动推导 |
| frontier | 已提交 token 范围、写者完成与可见性 |

每个 kernel 的读写都要经过同一映射，包括 prefill、decode、清零、snapshot、restore、投机回滚和重算。
packed batch 的 token/row/offset 不等于 slot。保留实际物理 stride，不因 reshape 后逻辑 shape 相同推断连续。

## 迁移步骤

1. 列出当前所有状态读写路径和紧凑 row 假设，建立参考状态检查。
2. 添加映射参数但使用 identity map，先证明数值和编译路径保持一致。
3. 测试非平凡置换，令相同逻辑请求映射到不同 slot，验证写者与消费者都使用映射。
4. 让请求生命周期独立于 batch compaction，删除只为 row 紧凑而做的大状态搬运；仍保留必要语义复制。
5. 取消/EOS 仅标 retiring；在途完成后清零/初始化，再发布新租约 generation。
6. 隔离测映射开销与省去字节，最终回到完整服务负载。

## 保守生命周期

```text
FREE → RESERVED → INITIALIZING → READY → IN_FLIGHT
                          ↑          ↓ complete
                          └──────── READY
READY/IN_FLIGHT → RETIRING → [全部访问排空] → RESETTING → FREE
任何完成/清理不确定 → QUARANTINED → [证明排空并恢复] → RESETTING
```

若有多个只读访问或异步传输，lease 统计所有读者；完成计数不能只看最后提交的一张图。
新租约发布需依赖 reset 完成。使用旧 generation 的回调必须报错或隔离，不得扣减新租约引用。
生命周期状态与 Runtime task dependency 是不同对象，但 reset/读写的设备顺序必须通过真实依赖保障。

## Kernel 与编译协同

逐层计算仍按有效 batch 合并；状态侧通过 slot 寻址。若 gather 间接访问成本大，可研究仅搬活动小片段，但需算入所有额外流量。
参数变化可能影响静态图、layout 和融合；比较 identity/non-identity 的真实生成代码和有效工作，不只验证 Host map。
未支持映射的 kernel 不可偷偷走紧凑索引；保持 reference/fallback，逐路径迁移后再扩大覆盖。

## 可读样例与验证

元数据租约样例 展示 generation、在途计数和 retiring 的保守规则，未分配或运行设备状态，不是完整 allocator。
本轮仅 AST 与库关系检查。正式设备验证阶段需故意延迟完成、跨代复用、不同长度、取消、prefix/回滚及边界状态真机验收。
[完整链路](../../workflows/chains/state-churn.md) 定义接受/拒绝与回退要求。


## 原状态寻址能力节点的合并说明

原 cap-state-addressing 为本实施的前置检查：所有实际读写 kernel 必须使用一致 row→slot 映射，不能只改 Host request 索引。
更新模型、backend、buffer 表示、拓扑或编译版本后，重查生成 ABI、kernel 实际访问与完整读写路径。当前并未证明目标模型已具备该能力；接口源码或 Host 映射表存在都不代替设备状态隔离验证。
