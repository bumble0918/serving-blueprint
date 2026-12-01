# KV Cache 管理

## 为什么需要 KV Cache

自回归生成在第 `t` 步需要访问此前位置产生的注意力键和值。如果每一步都重新计算全部历史 token，单个请求的总工作量会随序列长度快速增长。KV cache 把已经计算过的历史状态保存下来，使下一步只需要计算新增 token，并读取历史状态。

对一个请求而言，cache 的逻辑内容可以表示为：

```text
logical position 0, 1, 2, ... , sequence_length - 1
            ↕
physical storage locations
```

逻辑位置属于请求的生成状态。物理位置属于内存管理器。模型 runner 只应通过 cache view 访问物理存储，不能自行分配和释放全局 cache。

## Cache 的基本单位

系统需要选择一个可管理的分配单位，例如固定长度的 block。单位太小会增加元数据和映射开销，单位太大则会增加尾部浪费和回收粒度。

每个 cache block 需要至少有：

- 物理身份
- 可容纳的逻辑位置范围
- 使用的层、头和元素类型信息
- 所属请求或共享前缀的引用计数
- 是否已写满、可追加或可回收
- 可选的内容摘要和版本信息

KV manager 对外提供逻辑接口。

```python
class KVCacheManager:
    def reserve(self, request_id, token_capacity) -> Reservation: ...
    def append(self, reservation, token_count) -> CacheView: ...
    def view(self, reservation) -> CacheView: ...
    def share_prefix(self, key, length) -> SharedPrefix: ...
    def release(self, reservation) -> None: ...
```

## 资源生命周期

cache 资源的生命周期必须和请求状态绑定，但共享前缀可以有独立引用。

```text
free → reserved → active → sealed
                   │         │
                   └──────→ released
```

- reserved 表示已经承诺给请求，尚未被模型使用。
- active 表示已经包含可读状态。
- sealed 表示不能再被追加，适合共享或迁移。
- released 表示已经从请求引用中移除，等待重新分配。

释放动作必须幂等。请求取消、执行失败、超时和正常完成都应经过同一个释放入口。

## 分配和增长

请求的上下文会随生成增长，因此一次性按最大长度分配通常会浪费资源。增量分配需要解决两个问题。

- 下一步是否有足够的 block。
- 已经构造的 batch 是否能安全完成本步。

scheduler 应在计划阶段获得 reservation。cache manager 在 append 时只使用 reservation 允许的范围。

```python
def grow(request, additional_tokens):
    needed = cache_blocks_for(request.logical_length + additional_tokens)
    if not request.reservation.can_cover(needed):
        return ResourceUnavailable()
    mapping = request.reservation.extend(needed)
    return mapping
```

## 逻辑映射

cache view 应能描述每层或每个状态分量如何找到请求的历史内容。对于分页存储，view 通常包含 page table、有效长度和最后一页的有效位置。对于其他布局，也需要提供等价的逻辑索引能力。

映射必须满足：

- 逻辑位置顺序与模型位置一致。
- 已写入范围不会被未写入位置覆盖。
- 多请求之间没有未授权的物理别名。
- 共享只读范围不会被追加操作修改。
- 删除请求后，仍被其他请求引用的范围继续有效。

## 容量和回收

cache 容量不足时，manager 可以等待、拒绝、抢占或回收可重建状态。回收策略需要知道重建成本和请求优先级。

不能只根据最近使用时间回收。一个短期未访问的前缀可能具有很高的复用价值，而一个仍在运行的请求即使最近没有执行，也可能不能被回收。

回收前要确认：

- 没有执行中的 batch 持有该物理范围。
- 没有共享引用。
- 对应请求可以从剩余状态恢复，或者明确进入失败。
- 相关 page table 不会被后续异步操作读取。

## 一致性边界

一次 step 可能写入多个 cache block。建议把“本步可见长度”作为提交字段。模型执行完成前，其他请求和下一个计划不应读取未提交的新增范围。

```text
old committed length
        ↓ execute
new physical writes
        ↓ commit
new committed length
```

如果执行失败，未提交范围可以回收或重置。已经提交的范围则需要按照失败策略保留、重建或终止请求。

## 诊断信号

- cache 使用率快速上升但有效 token 数没有增加，可能存在释放遗漏。
- 分配失败集中发生在长请求，可能是增长预估或 block 粒度问题。
- 输出错误只在混合 batch 出现，优先检查逻辑到物理映射和 request id 对齐。
- 前缀命中后结果异常，优先检查 cache key、配置一致性和共享范围的可写性。
- 异步执行结束后出现随机错误，优先检查 reservation 和输入 buffer 的生命周期。
