---
id: "opt-tokenization-pool"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-api-output", "opt-cpu-affinity", "opt-response-cache", "opt-multimodal-input"]
sources: ["https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/architecture.md", "https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/user-guide/online-serving.md"]
tags: ["api-output", "tokenization-pool"]
---

# 有界 tokenization、模板处理与准备队列

## 改动与适用

before API 事件循环同步做长输入模板化/tokenize，或无限并发 CPU 准备挤占调度；after 把可并行准备放入有界执行队列，正确缓存稳定部分，保持服务线程可响应。适用于 tokenizer 排队/API CPU 上升而设备仍有 ready 工作空洞；准备成本很小或 GIL/实现不释放时，更多线程可能更慢。

## 支持与接线

固定架构中请求先经过 tokenizer 再进入 scheduler，但未证明有现成独立池。先测模板渲染、tokenize、IPC/拷贝和排队各段，检查 tokenizer 的线程安全与并行行为。已有池未接线则让 API await 有界 future；无实现时增加带请求 ID、取消和长度上限的准备任务，容量与请求准入共同约束，不先把全部输入复制到多个进程。

静态模板缓存必须按 tokenizer revision、chat template、特殊 token、thinking/tool 定义等身份区分。只能缓存语义稳定的片段；BPE 等边界可能跨拼接处，不能默认各片段 tokenize 后拼接等价于整体 tokenize。缓存 miss 和超长输入回到完整 reference。

## 调节与组合

从少量 worker 开始比较线程/进程的准备吞吐、IPC 字节和排队尾部，避免与 BLAS、采样及 Host runtime 线程过度订阅。结合[CPU/NUMA](../04-runtime/cpu-affinity.md)确认实际可用 cpuset，再调并发；池满按合同排队/拒绝，不能悄悄丢输入或改变截断规则。

## 验证与退出

逐 token ID 比较模板与 reference，覆盖 Unicode、特殊 token、多轮/tool 请求、空输入、取消和 worker 异常。观测 API 响应、队列年龄、Host RSS/CPU、TTFT 和有效吞吐；缓存命中高但 tokenize 错误仍必须退出。若设备无收益、IPC 或争用增加，缩池或保留同步小请求路径。

## 精确来源与缺口

[服务架构：Engine、Scheduler、Worker 与 Runner](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/architecture.md) 支撑 tokenizer→scheduler 路径；[在线服务：请求、流式事件和 usage](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/user-guide/online-serving.md) 明确 chat_template_kwargs 会影响格式化。池和模板缓存是本卡设计候选，材料未给可直接启用的 PyPTO 专用参数，需补目标 tokenizer 的并行与边界证据。
