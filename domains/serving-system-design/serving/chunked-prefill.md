# Chunked Prefill

## 为什么拆分 Prefill

长输入的 prefill 可能占用大量计算和 cache 分配时间。如果一次执行完整输入，正在生成的请求会长时间得不到 decode 机会，新请求的 TTFT 也会变差。

chunked prefill 把输入 token 范围拆成多个连续 chunk，每个 chunk 在独立的 engine step 中处理，同时保持请求的逻辑上下文连续。

```text
input tokens: [0 ............... n]
               [0 ... c] [c ... 2c] [2c ... n]
```

## Chunk 状态

每个请求需要记录：

- 输入总长度
- 已处理的输入 token 数
- 已提交的 cache 长度
- 下一个 chunk 的起始位置
- 剩余 prefill token 数
- 是否已经可以进入 decode

chunk 完成后，只能推进已提交长度。执行失败或取消时，恢复逻辑依据最后一个提交边界处理。

```python
def next_prefill_work(request, token_budget):
    remaining = request.input_length - request.prefill_committed
    count = min(remaining, token_budget)
    return Range(
        start=request.prefill_committed,
        count=count,
    )
```

## Chunk size 的取舍

chunk 太大时，prefill 仍然会阻塞 decode。chunk 太小时，调度和 kernel 启动开销增加，cache 写入也更碎片化。

chunk size 应由以下因素共同决定：

- 输入长度分布
- decode 的最低服务预算
- 单步计算和通信开销
- cache block 粒度
- 首 token 延迟目标
- batch 中其他请求的阶段

不要把固定 token 数当作普适最优值。应通过相同请求分布和相同指标测量。

## 与调度器的关系

chunked prefill 需要调度器把长输入视为多个可暂停工作单元。调度器可以在每个 step 中混合：

- 新请求的首个 prefill chunk
- 已开始请求的后续 prefill chunk
- 已完成 prefill 请求的 decode

调度器必须保证 decode 有最低进度，否则大量长输入仍然会造成 starvation。

## Cache 和位置

每个 chunk 的 token 位置必须接着上一个已提交 chunk。cache manager 可以提前预留后续空间，但 runner 只能读已提交历史和本 chunk 允许写入的范围。

跨 chunk 的位置、mask、page table 和 prefix cache 状态必须连续。把每个 chunk 当成独立请求会产生错误的 attention 语义。

## 取消和失败

取消可以发生在 chunk 之间，也可以发生在执行提交前后。提交边界应决定已写入 cache 是否可以继续作为前缀共享。未完整完成的私有范围通常应释放或重建，不能默认发布到 prefix cache。

如果服务支持重试，需要从最后一个已提交 chunk 重新构造输入，而不是依赖未确认的临时激活。

## 验证方法

- chunk size 为完整输入时退化为普通 prefill。
- 多个 chunk 的结果与一次完整 prefill 一致。
- chunk 边界落在 cache block 中间时位置和映射仍然正确。
- prefill 被 decode 插入时，两个阶段的请求状态都正确。
- 取消、失败和重试不会重复计算或错误复用未提交状态。
- TTFT、ITL、吞吐和每 step 开销按相同请求合同测量。
