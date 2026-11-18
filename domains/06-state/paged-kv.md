---
id: "opt-paged-kv"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-state", "opt-attention-execution", "opt-continuous-batching", "opt-prefix-state-budget", "opt-stable-state-slots"]
sources: ["https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/serving/memory/kv_cache.py", "https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/architecture.md"]
tags: ["state", "kv-cache", "paging", "block-table"]
---

# 分页 KV 分配、寻址与页生命周期

## 改动与适用

before 为每请求预留最大连续 KV 或扩容复制，碎片限制并发；after 固定物理页池按需要增长，通过 block table/slot mapping 交给 attention kernel。适用于动态长度和容量受限；短固定上下文、页表间接开销大或 kernel 不支持分页时不预设收益。分页 KV 不等于[稳定递推 state slot](stable-state-slots.md)。

## 当前支持与入口

[kv_cache.py：KvCacheManager](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/serving/memory/kv_cache.py) 已实现 KvCacheManager、allocate_blocks、slot_mapping_for_request/batch 及 grouped pool；[服务架构：Engine、Scheduler、Worker 与 Runner](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/architecture.md) 明确 scheduler 持逻辑页号、runner 持设备张量并转为 kernel 表。框架已有分页机制，不代表每模型 ABI 一致。已启用先测尾页浪费与局部池压力；已有未接线时打通 capacity→分配→worker 表→kernel；无分页 kernel 时必须先实现 gather/attention 访问，不能只改 Host allocator。

## 实施与调节

1. 按模型层/head/dtype/压缩/窗口定义实际每页字节与逻辑 token 对应。grouped KV 的独立 page size、partition 和 rolling history 要逐组核算，不能借用别组空页。
2. prefill/decode 追加前预留所需页及投机上界，输出与状态确认后推进已提交 frontier。每 step 捕获页表版本和读者租约，避免下一轮滚动表修改旧任务寻址。
3. 共享 prefix 增引用，仅完整不可变边界发布；尾页写入要隔离/COW 或按已有不覆盖协议处理。请求结束先退出调度，再等全部访问结束回页池。
4. 有限比较页大小/有效 token packing、页表上传与 kernel 变体；页越小不一定越好，查找和元数据成本会增加。失败分配走原准入/拒绝，不能靠忽略某组需求继续。

## 验证与退出

覆盖页边界、尾页、长短交错、共享后分支、滚动窗口、取消/迟到结果、容量耗尽和物理页复用。检查 token→物理位置、未激活区和请求隔离，比较完整输出/state。观测有效/预留字节、碎片、分配等待、页表成本与 SLO goodput。映射不一致、早复用或无净容量收益时回到已验证连续/原分页 reference。

## 精确来源与缺口

固定 kv_cache.py 的 ensure_group_blocks、retain/release_group_block_snapshot 和 cache publication 支撑分组/快照路径。attention kernel 的真实表格式、其他模型状态和异常完成安全仍需目标 runner 逐项证明。
