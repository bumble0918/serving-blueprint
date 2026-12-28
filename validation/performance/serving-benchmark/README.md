# Serving Benchmark 参考资料

本目录保存 Serving 性能测评的阶段方法和工具细节。它是按需读取的参考资料，不承担场景路由、瓶颈诊断、流程编排或验收判定。

| 阶段 | 读取 |
| --- | --- |
| 1 | 合同和预检：[contract.md](contract.md)、[aiperf.md](aiperf.md) |
| 2 | 固定长度基础场景：[fixed-profile.md](fixed-profile.md)，再按需要读取 `fixed/` 下的一个场景 |
| 3 | AgentX 轨迹：[agentx-trace.md](agentx-trace.md)、[aiperf.md](aiperf.md) |
| 4 | 结果分析：[analysis.md](analysis.md)，并回到 [症状路由树](../../../methodology/diagnostics/symptom-routing-tree.md) |
| 5 | 验收与反馈：回到 [validation/README.md](../../README.md)；失败优化边界记录到 [negative_boundaries.py](../../negative_boundaries.py) |

固定长度测试是 AgentX 轨迹的诊断代理，不能替代会话树、父子 Agent 依赖和真实缓存行为。所有资料都要求先确认 `pd-hybrid` 或 `pd-disaggregated`，并继承任务合同中的 AgentX concurrency。
