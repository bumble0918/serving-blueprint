---
id: "opt-expert-placement"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["opt-moe-execution", "opt-parallel-topology", "opt-comm-overlap"]
sources: ["https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/user-guide/parallel.md", "https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/weight-staging.md", "https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/deepseek_v4_flash_dspark/index.md"]
tags: ["parallel-comm", "moe", "expert-placement", "eplb"]
---

# MoE 专家放置、复制与负载均衡


## 具体改动与适用

将固定平均分配的专家布局改为基于真实路由负载的 placement；必要时为热点专家增加副本，再把 token 定向到语义相同的副本。
前提是模型已经具备正确的 EP dispatch、专家计算和 combine；尚无此路径先读 [MoE 执行](../07-model-execution/moe-execution.md)，不能只调专家编号。
适用于 rank/专家负载倾斜确实拖长步时间的场景；少量随机请求、所有 rank 都被同一共享层限制时不应先上在线 EPLB。

## 从没有到使能

先建立 global expert ID→physical rank/local expert slot 映射，权重/scale 的加载与路由表必须采用同一版本。
对现有均匀布局采每层专家 token 数、专家执行时间、溢出和 all-to-all 字节，按到达流/阶段分组；token 数只是工作量代理，不能替代实际耗时。
离线重排优先于在线迁移：根据多个有代表性的窗口做有限 placement，再重建分片权重和路由配置，并确认实际使用。

## 实施与调节

1. 区分 request→top-k 选择（模型数学）与 logical expert→physical copy（执行布局），只改后者；保留 gate 权重和 combine 顺序合同。
2. 估算每专家权重/scale、副本 HBM、不同 rank 通信距离和 grouped GEMM 效率，避免仅按命中数贪心。
3. 复制专家后，为每个 token 只选择一个等价物理副本；不得让复制导致重复计算后重复加权。
4. 若做在线迁移，先停止向旧映射提交新 step，完成权重拷贝/校验并原子发布新映射；旧 step 持有旧表到完成。失败则保留旧副本，不混用半套表。
5. 设重平衡窗口、最小驻留期和迁移预算，防止热点短期变化导致频繁搬权重；这些是待测策略，不给统一阈值。

## 验证与退出

覆盖专家为空、所有 token 命中同一专家、非整除分片、满容量、相同专家多副本和新旧 epoch 交接。
对照每 token 路由/权重、输出与状态，记录是否有 token drop；不能通过改变 top-k 或丢弃拥塞 token 来声称纯 placement 优化。
测最慢 rank、dispatch/GEMM/combine、额外权重常驻与迁移流量、ITL/TTFT/goodput；把负载窗口变化算入实验。
若均衡收益小于新增通信/容量损失，回固定布局；在线切回同样需等旧映射排空。

## 精确来源与剩余缺口

- [Serving parallel](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/user-guide/parallel.md)：“Overlapped Placement”说明 attention DP 与 MoE EP 可复用 rank，具体模型宽度受约束。
- [权重 staging](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/weight-staging.md)：“Rule and Layout Contracts”与 ExpertWeightRule 给加载/placement 接口方向，不是 EPLB 控制器。
- [DSpark 模型指导](https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/deepseek_v4_flash_dspark/index.md)：该模型的实际并行与 MoE 路径示例，不外推到新模型。
本卡的在线重平衡和专家复制为条件化设计，未核实当前 Serving 有通用 EPLB 开关，不虚构使能参数。
