---
id: "opt-shape-buckets"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-compilation", "opt-layer-batching", "opt-compile-cache", "opt-speculative-length"]
sources: ["https://github.com/hw-native-sys/pypto/blob/15b212fcb69fc5133a2b288fc2f07637653c1daa/docs/en/user/execution/00-compile.md", "https://github.com/hw-native-sys/pypto/blob/15b212fcb69fc5133a2b288fc2f07637653c1daa/docs/en/dev/10-jit-cache.md#statistics-and-cli", "https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/qwen3_14b/paged_attention_pypto.md", "https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/models/deepseek-v4/mtp.md#8-device-dpep-serving"]
tags: ["compilation", "shape-buckets", "active-extent", "specialization", "padding"]
---

# 有限 shape bucket、动态有效区与多版本路由


## 从最大图改成有限覆盖

改动前，全部请求使用最大 batch/长度 shape，或每个细小形状变化都重新编译；改动后，按线上分布选择有限物理容量 bucket，用 active extent 指明本步真实工作，再为超出覆盖者提供通用路径。bucket 解决 padding、编译数量与路由权衡；动态维不自动消除 padded FLOPs，动态 scalar 也不一定触发新 specialization，必须先看所用 JIT 的 key 和生成循环。

## 检查与修改步骤

记录 prefill/decode/MTP 各自的 batch、token rows、KV长度、head与格式分布，分清“影响编译 specialization 的轴”和“可运行时传入的轴”。[Compiling / Concept、Mechanics、Edge Cases](https://github.com/hw-native-sys/pypto/blob/15b212fcb69fc5133a2b288fc2f07637653c1daa/docs/en/user/execution/00-compile.md) 说明 JIT 依据 sample argument shapes 特化；[JIT / Statistics and CLI](https://github.com/hw-native-sys/pypto/blob/15b212fcb69fc5133a2b288fc2f07637653c1daa/docs/en/dev/10-jit-cache.md#statistics-and-cli) 进一步说明该版本 scalar 是 runtime value，不再选择 artifact，不能靠改变 scalar 假定生成了不同图。

先保留最大可用路径，依据负载选少量热点 bucket，预编译/准备后登记输入容量、格式、输出方向、workspace 与平台。路由选能容纳有效行的适用项；active extent、seq-lens、block table 和 slot mapping 都必须进入实际计算，不可只减少 Host 输出切片。填充行在归约中用正确 identity，副作用如 KV append、采样计数、RNG 和缓存发布须完全屏蔽。prefill 一个请求多行、投机验证多个候选，要按 token rows 算容量，不把请求数当有效行数。超出容量时走通用/更大 bucket 或有合同的分块，不能截断输入。

## 调节与验证

以“padding 工作＋版本常驻/编译成本＋路由成本”选 bucket，而非追求命中率本身；统计每项 active/capacity、命中/回退、编译 miss、warmup、workspace 峰值及用户尾延迟。小 bucket 多了可能减少算术但增加对象/二进制/内存，改变并发时还会改变图的有效并行度。验证每个边界的前一项/等于/后一项、batch 扩缩、空闲后复用、非整页与请求取消；污染未用行检查它们不被读出或提交。比较相同真实 token 工作与质量，不能把 padding 当吞吐。

## 来源、回退与未决点

[Page Attention §2.3 Dynamic dimensions change only the descriptor](https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/qwen3_14b/paged_attention_pypto.md) 支撑 descriptor 的 active-batch 与物理布局分离；[MTP decode tile 与 K 的关系](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/models/deepseek-v4/mtp.md#8-device-dpep-serving) 表明投机长度也能改变可容纳并发。来源未提供通用自动 bucket router；本卡路由策略是待适配设计。若特化覆盖或收益不足，撤掉相关 bucket 并等在途消费者完成后释放产物，保留完整通用执行。
