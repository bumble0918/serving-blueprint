# Prefill 和 Decode 分离

## 分离的动机

prefill 和 decode 的资源形态不同。prefill 通常处理较多输入 token，decode 通常持续进行小步增量计算。把两者放在同一执行池中，可以简化状态管理，但可能造成阶段互相干扰。

PD disaggregation 将它们拆到不同的服务池：

```text
client
  → router
  → prefill worker
       计算输入上下文
       生成可传递的 KV/state
  → transfer
  → decode worker
       继续生成
  → client
```

分离的代价是状态传输、路由、故障恢复和一致性管理。只有当这些成本被吞吐或延迟收益抵消时，分离才有意义。

## 跨服务状态合同

prefill worker 不能只传一组不带身份的 tensor。传输对象需要包含：

- 请求身份和服务版本
- 模型和权重身份
- tokenizer 和输入摘要
- 已完成的逻辑 token 范围
- KV 或其他 state 的布局、类型和分片信息
- cache block 或传输 buffer 的生命周期
- 校验信息和过期时间

```python
@dataclass
class PrefillArtifact:
    request_id: str
    model_identity: str
    committed_length: int
    state_layout: Layout
    state_handles: list[StateHandle]
    checksum: str
    expires_at: float
```

decode worker 只有在验证 artifact 兼容后，才能接管请求。

## 路由和所有权

请求在 prefill 阶段由 prefill worker 持有。状态传输成功、decode worker 确认接收后，所有权才转移。

```text
prefill-owned
    → transfer-started
    → transfer-complete
    → decode-accepted
    → decode-owned
```

任何中间失败都需要决定由原 worker 重试、重新计算或向客户端返回失败。不能让两个 worker 同时认为自己可以推进同一个请求。

## 传输和背压

传输系统需要处理：

- 状态大小随上下文长度增长。
- 多个请求同时完成 prefill。
- decode worker 暂时没有接纳能力。
- 传输失败、超时和重试。
- 状态传输与计算的重叠。

router 应根据 decode 池的可用容量做接纳控制。只扩大 prefill 池会把状态堆积在传输队列中，最终增加内存和 TTFT。

## Prefix cache 的边界

prefill 和 decode 分离后，前缀缓存可能位于不同的 worker 池。cache key 需要包含池或状态位置的作用域，或者路由器需要保证相同前缀回到可见该状态的 worker。

跨池共享需要额外的状态复制和引用协议。不能因为两个 worker 使用相同模型就认为物理 cache 可直接复用。

## 取消、失败和恢复

取消时需要向当前 owner 和正在传输的对象发送终止信号。状态传输成功但 decode 尚未接纳时，artifact 仍需要有明确的过期和释放路径。

worker 失败时，恢复策略可以是：

- 从输入重新执行 prefill。
- 从已持久化的状态恢复。
- 结束请求并报告可重试错误。

恢复策略取决于状态是否完整、是否已向客户端交付输出以及重新计算成本。

## 验证方法

- 同一请求在合并服务和分离服务中产生一致结果。
- 状态布局、长度和 checksum 不一致时被拒绝。
- decode 池满时，prefill 不会无限制地继续积压。
- 传输失败和 worker 重启不会造成重复输出。
- 状态释放覆盖源 worker、传输队列和目标 worker 的所有引用。
- 指标分别报告 prefill、传输、decode 和 router 等待时间。
