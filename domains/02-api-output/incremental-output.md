---
id: "opt-incremental-output"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-api-output", "opt-stream-backpressure", "opt-device-sampling", "opt-structured-output"]
sources: ["https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/user-guide/online-serving.md", "https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/architecture.md"]
tags: ["api-output", "incremental-output"]
---

# 增量文本输出与事件通知

## 改动、适用与排除

before 每 token 解码全部历史并发送累计字符串，Host 工作随输出增长；after 保留每请求 detokenizer 状态，只发布已确定的文本增量，并合并必要事件通知。长输出、大量并发连接且输出侧 CPU/ITL 增长时值得引入；已是增量路径或客户端网络占主导时先测反证。

## 当前支持与使能

固定版本在线服务已定义 SSE text delta、最终 usage 与 DONE；这不证明内部解码复杂度为线性。先沿生成 token→engine output→HTTP adapter 定位全历史 decode、字符串复制和每 token 通知。若已有增量器未接入，接到每请求生命周期；若缺实现，增加 token 缓冲、已提交文本游标与 stop matcher，不更改模型 token 序列。

1. 对不可确定的 Unicode/字节边界保留尾部缓冲，只有不可撤销文本可发布；不能假定一个 token 等于一个字符。
2. stop 字符串可跨 token/事件，保留必要后缀再匹配；EOS、长度结束、取消和错误分别收尾，避免先发出 stop 内容再撤回。
3. 输出通知走有界队列，批量唤醒/合并以受限时间和字节为单位；模型完成和用户可见延迟分别计时。最终 usage 来自真实 token 计数，不由文本长度推导。

## 调节与组合

先单独换增量器，再调事件合并间隔/大小，与[背压](stream-backpressure.md)共享有界缓冲。过度合并会改善 CPU 却损害 TTFT/ITL；不为吞吐把首 token 隐藏到大批次。

## 机制特定验证与退出

覆盖多字节字符、空 delta、跨边界 stop、多 token stop、长输出、tool-call 文本、断连及最后一个事件。逐字节比较最终文本与 reference，同时校验 token usage/finish reason 和事件顺序。观测每 token 解码时间、分配量、队列峰值和客户端 ITL；语义不一致或尾延迟恶化即恢复原 adapter。

## 精确来源与缺口

[在线服务：请求、流式事件和 usage](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/user-guide/online-serving.md) 支撑对外增量与最终 usage 合同；[服务架构：Engine、Scheduler、Worker 与 Runner](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/architecture.md) 支撑 API/engine 分工。当前材料未审阅内部 detokenizer 的具体增量实现，本卡为改造指导，不声称已有可直接开启的配置。
