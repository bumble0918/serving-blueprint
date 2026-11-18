---
id: "opt-multimodal-input"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-api-output", "opt-continuous-batching", "opt-prefix-state-budget", "opt-model-compilation"]
sources: ["https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/model-integration.md"]
tags: ["api-output", "multimodal-input"]
---

# 多模态输入准备、encoder 缓存与调度

## 条件化机制与 before/after

可选高级机制，仅面向模型原生支持的图像、音频或视频输入。before 把昂贵预处理/encoder 当普通文本准备或每次重复计算；after 显式计量并调度预处理和 encoder，合法复用确定性结果。纯文本模型不适用；不能通过丢帧、缩图或截音偷偷改变质量合同。

## 支持状态

已审阅的 serving 架构只证明可扩展 Executor/Runner；没有证明该 pin 已支持某种多模态 API、processor 或 encoder。先列模型 processor、encoder、投影、位置编码与文本融合的完整路径；无实现时属于模型接入，不能用一个虚构开关代替。已有模型路径未启用时接通 API→processor→worker，已启用才优化缓存/调度。

## 引入与调节动作

1. 请求准备阶段验证格式、大小和解码成本上限，输出带原始内容身份和有效长度的不可变任务；把 CPU 解码、encoder NPU 时间与语言模型 prefill 分开记账。
2. 在 worker 增加 encoder 批次与语言侧 embedding/位置映射，向 scheduler 报告实际 encoder 输出 token/状态容量，而非按文件字节估算 KV。
3. 仅缓存确定性、同 processor/模型/权重/精度/裁剪参数的结果，包含租户权限；选择缓存编码结果还是中间 embedding，要计入传输、容量和复用收益。
4. 依 shape/时长做有限 bucket，有界并行准备和 encoder 队列；若共享设备，与 decode SLO 联合预算，防止大图/长音频阻塞全部文本请求。

## 验证与退出

固定预处理参数，比较 encoder 输出与最终任务质量；覆盖混合模态、多段位置、空/损坏媒体、超限、断连和缓存身份变化。观测预处理/encoder/语言模型分段 TTFT、峰值内存及文本请求尾延迟。缓存命中但布局/位置或内容不同就禁用；容量和 SLO 不划算则回到无缓存或分池 reference。

## 精确来源与缺口

[模型接入：Executor/Runner 合同](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/model-integration.md) 支撑新增模型 Executor/Runner 的接入职责，不能证明多模态已实现。尚缺目标模型原始 processor 规范、encoder kernel 和 API 格式；未取得这些证据前不承诺兼容性或收益。
