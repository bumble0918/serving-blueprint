# Prefix Cache

## 前缀复用的原理

多个请求可能拥有相同的输入前缀。由于前缀的模型状态只由前缀 token 和相关执行配置决定，可以把已经计算过的状态复用给后续请求，减少重复 prefill。

复用的关键不是“文本相同”，而是以下输入在语义上全部相同：

- token 序列和边界
- tokenizer 和特殊 token 规则
- 模型和权重身份
- 影响前向的执行配置
- cache 数据类型和布局
- 位置编码或上下文偏置规则
- 租户和安全隔离范围

因此 prefix key 必须是这些条件的规范化摘要，不能只使用原始字符串哈希。

## 缓存结构

前缀 cache 通常需要把序列前缀组织成可查找的树或其他索引结构。每个节点代表一段连续 token 和对应的已提交状态。

```text
root
 ├── prefix A ── prefix A1
 └── prefix B ── prefix B1
```

查询时找到最长的可复用前缀。命中长度不能超过已提交和已封存的 cache 范围。

```python
def lookup_prefix(request):
    key = make_prefix_key(request)
    node = index.root
    matched = 0
    for token in request.input_tokens:
        child = node.child(key, token)
        if child is None or not child.is_compatible(request):
            break
        node = child
        matched += child.token_count
    return node, matched
```

## 命中后的请求状态

命中前缀后，请求不能简单地从队列中删除。它需要获得一个新的 cache reservation，并记录：

- 共享前缀的引用
- 已有逻辑长度
- 尚未计算的输入 token 范围
- 后续生成的私有追加范围
- 与共享 block 关联的释放责任

命中后仍有输入 token 时，请求进入剩余 prefill。完全命中时，可以直接进入 decode，但必须确认 sampler 和模型位置状态已经正确初始化。

## 写入和封存

只有执行成功并且状态完整的范围才能进入 prefix index。执行中的 block、部分失败的 block 和含有请求私有信息的范围不能直接封存。

```python
def publish_prefix(request, committed_range):
    if not committed_range.complete:
        return
    if request.cancelled or request.failed:
        return
    if not compatible_for_sharing(request):
        return
    prefix_index.insert(
        key=request.prefix_key,
        token_range=committed_range,
        cache_ref=retain_shared_blocks(committed_range),
    )
```

## 淘汰和引用

prefix cache 同时受容量和复用价值约束。可以使用最近使用时间、访问频率、占用大小、重建成本和租户策略构成淘汰分数。

淘汰只删除索引引用。物理 block 只有在以下引用都消失后才能回收：

- prefix index
- 使用该前缀的活动请求
- 运行中的执行计划
- 正在进行的迁移或传输

## 与生成配置的关系

温度和 top-p 通常只影响采样，不影响前缀状态，因此可以共享同一前向 cache。某些会改变模型输入或位置状态的选项则必须进入 key。

任何配置是否进入 key，都应根据“它是否可能改变被复用状态”判断，而不是根据参数名字判断。无法证明兼容时，应放弃命中并重新计算。

## 安全和隔离

前缀缓存可能使不同请求共享物理状态。服务必须明确允许的共享边界。需要隔离时，把租户、权限、模型版本或安全域纳入 key，或者完全关闭跨边界复用。

不能把完整输入、用户信息或原始文本保存在公共索引的可观测字段中。诊断只记录命中长度、配置摘要和统计信息。

## 验证方法

- 首次请求和相同前缀的后续请求输出一致。
- 相同文本但不同 tokenizer、模型版本或位置配置不会错误命中。
- 部分命中、完全命中和无命中都能正确进入后续状态。
- 共享前缀被多个请求使用时，任何一个请求的追加都不会修改共享页。
- 淘汰和请求完成的并发交错不会产生 use-after-free。
- cache 命中只减少重复计算，不改变对外 usage 和延迟字段的定义。
