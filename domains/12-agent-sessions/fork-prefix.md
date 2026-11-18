---
id: "opt-fork-prefix"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["opt-prefix-state-budget", "opt-stable-state-slots", "opt-job-critical-path", "opt-cost-admission"]
sources: ["https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/serving/memory/kv_cache.py", "https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/user-guide/tool-calling.md"]
tags: ["agent-sessions", "fork", "cow", "cancellation", "prefix"]
---

# 多分支生成的前缀共享、COW 与取消传播


## 具体改动与适用

把同一已确认 prefix 的 N 个分支各自复制完整状态，改为共享只读 prefix，各分支独占可写 suffix；join/race 后及时终止不再需要的分支。
适用于 best-of-N、搜索、多候选工具规划等 fork/join 负载。语义不同的前缀、adapter 或位置编码不得仅因形状相同而共享。
共享机制以[基础 prefix 卡](../06-state/prefix-state-budget.md)为前提；若仅单轮无复用，引用计数/COW 可能是额外成本。

## 支持检查与使能

确认缓存具备 immutable committed prefix、引用/lease、共享尾页 COW 与模型其他状态快照。
没有分支接口时先在单父→双子请求上做显式共享，两个子请求仍拥有独立 request/RNG/parser/frontier；不把同一可变递推 slot 交给多个分支。
若状态不支持 COW，允许 KV 共享而小型递推状态复制，但必须列出真实复制字节和 reset 规则。

## 实施与策略

1. fork 仅从已提交、可恢复的 token 边界发生，父 checkpoint 在所有子引用结束前保留；未完成的 decode 输出不能作为共享事实。
2. 为每个子请求分配 suffix/状态 lease，首次写共享尾页前复制必要数据；子分支扩展不得修改父或兄弟的已发布缓存。
3. 在 job coordinator 定义 all、any、race 等 join 条件；先确认获胜结果可提交，再沿子任务树传播取消。
4. 取消停止后续调度并抑制响应，在途完成后才减缓存引用；重复取消和父级失败需要幂等处理。
5. 按 job 限分支数、活跃 token 与驻留状态，避免一个搜索任务占满所有 batch；剪枝依据不得偷改原任务质量标准。

## 调节、验证与退出

比较共享页大小/保留期、分支并发和渐进展开，统计 COW 放大与命中收益；过细分支可能被重复 metadata 和调度主导。
覆盖相同 prefix 不同采样、父请求结束、兄弟交错完成、race 取消、fork 后 cache eviction、重复 release 与旧 generation。
核对每分支 token/状态隔离和最终 job 输出，测 job 完成时间、成功率、HBM 峰值、取消后残留设备时间与总 goodput。
若共享与回收无法证明，退回独立请求/状态复制；记录资源代价，不用少开分支伪装同算法收益。

## 精确来源与边界

- [Serving prefix/cache 实现](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/serving/memory/kv_cache.py)：查看实际缓存组与请求引用，不能据此推断任意模型已经暴露 fork API。
- [Serving tool calling](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/user-guide/tool-calling.md)：工具消息与会话身份，分支 coordinator/任务树仍需上层实现。
本卡的 job fork/join 协议为库内设计指导，没有对应的通用 PyPTO/Simpler 公共 API 或真机结果。
