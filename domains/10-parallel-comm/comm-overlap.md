---
id: "opt-comm-overlap"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["opt-parallel-topology", "opt-transfer-overlap", "opt-dependency-scope", "opt-moe-execution"]
sources: ["https://github.com/hw-native-sys/pto-isa/blob/f83d4b7e4be0a4ca9805944ae2d9ce8c84e581f7/agents/skills/pto-comm-isa-reference/SKILL.md", "https://github.com/hw-native-sys/pto-isa/blob/f83d4b7e4be0a4ca9805944ae2d9ce8c84e581f7/agents/skills/pto-comm-performance-optimization/SKILL.md", "https://github.com/hw-native-sys/pto-isa/blob/f83d4b7e4be0a4ca9805944ae2d9ce8c84e581f7/agents/skills/pto-comm-testing-debug/SKILL.md", "https://github.com/hw-native-sys/simpler/blob/31f9e72ee6832cd198b77df18c1c305e7fd83676/docs/comm-domain.md"]
tags: ["parallel-comm", "collective", "overlap", "communication"]
---

# 使能分布式通信并重叠关键路径上的计算


## 具体改动与触发

把“整段计算结束→全量通信→下一段计算”的串行路径改成有界分块的生产、传输和消费流水；先使能正确通信，再判断是否有独立工作可重叠。
适用于 collective/点对点等待确实暴露于请求关键路径的多 rank 服务。通信已隐藏、链路饱和或没有独立消费者时，不预设 overlap 有收益。

## 支持检查与最小接入

未支持通信时，先选实际平台可用的 collective 或 PTO 通信原语，建立 rank group、可访问远端窗口、buffer layout 和完成协议。
已有通信时核对 payload dtype/count、root/成员、调用顺序、流或队列以及错误传播；不能仅凭 API 名称判断异步。
先保留同步 collective 为 reference，测多个实际消息大小的启动时间、持续带宽和 rank skew。

## 如何改

1. 从 TP 投影或 EP dispatch 等真实调用点标出 producer→payload→remote consumer，定义一个 chunk 的完整有效范围和 epoch。
2. 给 ping/pong 两块独立存储；producer 完成后才能通知发送，接收成功并建立可见性后才能消费，所有读者结束后才覆写。
3. 为通信与独立计算建立版本支持的队列/任务依赖，保留最终 join；不能删掉依赖、signal 或 cache 操作来制造表面重叠。
4. 限制在途 chunk 和远端 credit。若接收/发送需要相同稀缺核或队列，先检查启动对称性，避免一方占满资源等待另一方。
5. 分别定义两端退役：源 buffer 在传输协议确认不再读取后可复用，零拷贝/远端直接读可能要求更晚的消费者完成；目的 buffer 则等全部消费者结束。timeout 只进入失败隔离，不授权任一端复用。

## 调节与代价

调 chunk 大小、pipeline 深度、通信 block 数和算法（如 ring/mesh），逐个控制变量。
块太小增加启动、信号与提交成本，太大推迟首个可消费数据；共享 HBM/互联/核资源会使独立运行较快的两段合起来变慢。
只聚合独立且顺序匹配的消息，不能跨需提前消费的边界。数值归约改为原子加属于算法变化，应单独验证误差和确定性。

## 验证与退出

覆盖非整除 payload、空分片、不同 rank 延迟、重复运行、乱序完成、旧 signal、容量耗尽与一侧失败。
时间线必须观察到实际重叠且最终 completion 提前；依赖图上无边或更高 busy 比例不是性能证明。
报告 payload 启动/传输/等待、rank skew、总体 wall、SLO goodput 和资源。无 E2E 收益或活性无法证明则恢复同步路径，排空在途后切换。

## 精确来源与边界

- [PTO 通信 ISA](https://github.com/hw-native-sys/pto-isa/blob/f83d4b7e4be0a4ca9805944ae2d9ce8c84e581f7/agents/skills/pto-comm-isa-reference/SKILL.md)：“指令分类”“约束”区分 UB 中转与 GM→GM DMA，异步原语有布局和平台限制。
- [PTO 通信优化](https://github.com/hw-native-sys/pto-isa/blob/f83d4b7e4be0a4ca9805944ae2d9ce8c84e581f7/agents/skills/pto-comm-performance-optimization/SKILL.md)：分块、双缓冲、算法/同步选择；文中经验阈值和收益比例不是本库全局门槛。
- [PTO 通信测试](https://github.com/hw-native-sys/pto-isa/blob/f83d4b7e4be0a4ca9805944ae2d9ce8c84e581f7/agents/skills/pto-comm-testing-debug/SKILL.md)：signal、边界、重复运行和硬件测试入口；本卡不采用事后放宽容差的方法。
- [Simpler comm domain](https://github.com/hw-native-sys/simpler/blob/31f9e72ee6832cd198b77df18c1c305e7fd83676/docs/comm-domain.md)：实际通信域生命周期，使用前核对该 backend 和初始化模式。
以上为静态资料，不证明新服务已经接入这些原语或两套版本可任意组合。
