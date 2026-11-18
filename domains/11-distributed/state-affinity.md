---
id: "opt-state-affinity"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["opt-prefix-state-budget", "opt-autoscaling", "opt-fault-recovery", "opt-fork-prefix"]
sources: ["https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/user-guide/multi-node-routing.md", "https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/user-guide/parallel.md"]
tags: ["distributed", "routing", "affinity", "replica"]
---

# 使能多副本路由并权衡状态亲和与排队


## 具体改动与适用

从无状态轮询或单副本入口，改为能识别模型兼容性、运行负载和会话 prefix 位置的路由；优先复用状态，但在排队代价过高时允许重路由并重新 prefill。
适用于多副本、多轮会话或共享前缀。无可复用 prefix 的随机短请求，亲和可能只制造负载倾斜。
亲和是选 replica，不代表自动跨副本迁移 KV，也不保证 prefix 尚未淘汰。

## 当前支持与使能

检查 router 是否具备 replica 注册/健康状态、session 标识、负载计数和亲和表；模型节点是否真的启用可命中的 prefix cache。
若无实现，先用兼容模型副本和有界负载路由建立 baseline，再增加 session→replica 映射；不把路由 token 长度假设成所有 router 都有的输入。
在审阅的 Serving 文档中，外部 router 保留原请求体且不 tokenize，其 outstanding 计数是请求数，不能称作 token-aware；引擎内部 replica 选取是另一路径。

## 具体接线与策略

1. 模型名、权重/adapter、tokenizer/template 与 API 能力一致的 replica 才能进入同一候选池。
2. 给每个会话一个稳定路由 key，首轮选择负载低且 ready 的节点，后续转发同一 key；只把已经确认的 prefix 状态视为可复用。
3. 比较“已有 cache 节省的 prefill 时间”与“该节点额外排队”。可先用保守 slack/TTL，再研究按 token 成本的估计；不得用缓存 hit rate 单独优化。
4. 节点 draining/unhealthy 时解除未来请求亲和；已开始的流不能悄悄切到另一节点续接。需要迁移时另建有状态转移协议。
5. 缩容按[排空机制](autoscaling.md)处理，不通过删除 pin 直接回收活跃请求状态。

## 调节、验证与退出

调节亲和 slack、session TTL、状态表上限和负载估计窗口；session TTL 只释放路由偏好，cache eviction 仍由节点管理。
重放多轮、共享前缀与随机请求混合负载，覆盖 cache eviction、pin 过期、突发、失联及同 session 并发。
检查跨租户隔离、模型身份与请求输出不混淆，观测 TTFT/ITL、队列、实际命中/重算、最慢节点、总体 goodput。
若严格亲和导致尾延迟恶化，降低偏好或回负载路由；成功必须在同副本数量/资源预算下比较。

## 精确来源与边界

- [Serving Multi-Node Routing](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/user-guide/multi-node-routing.md)：“Session Affinity”“Tuning”“Limits”给 `X-Session-Id`、slack、TTL、无自动 retry 和 outstanding 定义；这些是该固定版本的接口事实。
- [Serving parallel](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/user-guide/parallel.md)：引擎内 replica 路由与外部 router 不能混称。
跨副本 cache-aware 调度或 token 预测若当前没有实现，属于新增候选；本卡未测亲和收益，不给固定 slack 默认推荐。
