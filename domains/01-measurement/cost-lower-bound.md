---
id: "opt-cost-lower-bound"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-measurement", "opt-cost-admission", "opt-quantization", "opt-streaming-state"]
sources: ["https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/debug-and-tune/performance-tuning.md"]
tags: ["measurement", "cost-lower-bound"]
---

# 用实际字节、计算与资源成本筛选候选

## 用途与边界

这是决策方法，本身不提速。before 用理论峰值或历史倍率选优化；after 从当前实际流量和可消除部分估计收益上界，再决定是否值得实现。适用于带宽、计算、HBM 容量、Host 或成本限制；模型字节总量不等于每步实际传输，理论下界也不是实测延迟。

## 支持与输入

现有 profiler、tensor/layout 与分配记录可提供输入，但本库没有统一自动成本模型。无实测时记录上下界与假设；已有统计未启用时只采目标区间；已采集则核对 dtype、物理 padding、有效行和驻留状态。不要用最大图容量冒充有效 token 数。

## 建模动作

1. 按 prefill/decode、batch/context 档位列权重读取、KV/state 读写、metadata、临时物化、H2D/D2H、通信字节及实际算术量；分清一次性加载、每层、每 step 与每请求成本。
2. 对计算/带宽受限区间分别用工作量÷可信吞吐估下界；吞吐来自相近形状与实际平台，不能跨 A2/A3/A5 照搬。多个可重叠引擎取关键路径约束，不相加所有 busy。
3. 写候选省去什么：如纯 compaction 字节可消除，必要状态复制不能消除；新增映射、workspace、padding、同步和冷编译要扣回。
4. 检查容量是否换得有效并发，以及是否在 SLO 内；成本分母包括所有 P/D 池、副本、空闲资源和失败重试，分别给每有效 token 与每成功任务成本。

## 调节、验证与否决

先扫有限代表档位，检验从带宽转向计算或调度瓶颈的转折点；下界用于排除不可能的收益，不用于宣称达成。比较估算和 profiler 流量/时间偏差，偏差大先修模型。若最多能省的关键路径时间不足噪声或新增内存越界，停止该候选；若服务收益仅来自扩大资源，要按相同资源合同重比。

## 精确来源与缺口

[性能调优：计时与瓶颈判别](https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/debug-and-tune/performance-tuning.md) 支撑实际工作量、资源和瓶颈分析。模型具体 FLOPs、物理流量与部署价格须由当前模型/平台填入；本卡不提供通用峰值、价格或保证倍率。
