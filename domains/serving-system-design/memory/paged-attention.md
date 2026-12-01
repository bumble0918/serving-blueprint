# Paged Attention

## 从内存问题推导分页

如果每个请求都要求一段连续的 KV 存储，动态到达和动态结束会产生两个问题。

- 请求长度不同，连续区域难以预测和复用。
- 请求结束后留下的空洞可能无法满足新的大块分配。

分页把逻辑序列切成固定长度的页，将每页映射到可独立分配的物理 block。模型仍然按逻辑位置读取历史状态，attention 执行通过 page table 找到物理位置。

```text
logical sequence:  [page 0][page 1][page 2]
                     │       │       │
page table:          12       4       19
                     │       │       │
physical pool:      block12 block4 block19
```

分页解决的是分配和回收的粒度问题。它不会自动解决带宽、计算量或调度问题。

## 页面元数据

每个请求的 page table 至少需要：

- 逻辑页到物理 block 的映射
- 已提交的逻辑长度
- 最后一页的有效 token 数
- 每层或每种状态的布局信息
- 是否存在共享只读页

执行计划需要同时携带 query 位置和 page table。attention kernel 或其他执行实现不能仅凭输入 token 数推断历史 cache。

## 读取和追加

在一个生成 step 中，attention 通常完成两种操作。

1. 对当前 query 读取历史页和本步可见的状态。
2. 将当前 token 的新状态追加到最后一页或新分配的页。

通用伪代码如下。

```python
def paged_attention(query, page_table, logical_length, block_size):
    output = zeros_like_query(query)
    for logical_start in range(0, logical_length, block_size):
        page_index = logical_start // block_size
        physical_block = page_table[page_index]
        valid = min(block_size, logical_length - logical_start)
        keys = load_keys(physical_block, valid)
        values = load_values(physical_block, valid)
        output = online_attention_update(output, query, keys, values)
    return output
```

真实实现会把循环映射到批量和并行执行，并使用专用的 plan metadata。这里的关键约束是逻辑顺序、有效长度和物理映射必须一致。

## Block size 的取舍

较小的 block 可以减少尾部浪费和提高回收粒度，但会增加：

- page table 大小
- 间接寻址次数
- 调度和元数据传输
- cache 管理器的操作次数

较大的 block 可以降低元数据成本，但会增加短请求的浪费，并降低前缀共享和回收的灵活性。block size 应根据请求长度分布、状态元素大小、执行实现和目标指标共同选择。

## 混合 batch

分页让不同长度的请求可以放入同一执行 batch。每个请求仍然需要独立的：

- query 起始位置
- query 长度
- page table 起始位置
- page table 长度
- 最后一页有效长度

这些元数据通常被压缩成数组加 offset 的形式，避免为每个请求执行大量小对象操作。

```text
query_indptr       = [0, q0, q0+q1, ...]
page_table_indptr  = [0, p0, p0+p1, ...]
page_table_indices = [all physical block ids]
```

## 写入一致性

追加写入和读取必须遵循明确顺序。常见的安全顺序是：

1. scheduler 预留新的物理页。
2. runner 获得写入位置。
3. 模型产生新状态并写入。
4. attention 使用本步允许可见的状态。
5. 执行成功后提交新的逻辑长度。

如果模型执行需要先写入再读取本步状态，也要把这一规则写入 runner 合同，并验证同一 token 不会被重复计入。

## 分页与共享

共享前缀可以让多个请求的 page table 指向相同物理 block。共享 block 必须只读，追加内容必须落到请求自己的 block。引用计数需要覆盖：

- 请求引用
- prefix index 引用
- 正在执行的 batch 引用
- 异步传输或迁移引用

## 验证方法

- 单请求连续存储和分页存储产生相同输出。
- 不同长度请求混合执行时，page table 和有效尾页正确。
- block 恰好填满、只使用一个 token 和跨页追加都有测试。
- 释放一个共享前缀请求不会破坏其他请求。
- 执行失败和取消不会留下可被错误复用的脏页。
