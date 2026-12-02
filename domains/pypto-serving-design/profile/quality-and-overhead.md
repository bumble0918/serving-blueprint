# Profile 质量与开销

## Evidence 状态

| 状态 | 条件 |
| --- | --- |
| complete | serving trace、所有预期 rank 的 native Host trace、时间域、运行身份和关联字段完整 |
| partial | 缺少部分 rank、事件或请求，但覆盖范围和缺口明确 |
| invalid | 来源 run、时间域、单位或身份无法证明一致 |
| failed | 启动、写入、关闭、转换或合并失败 |

complete 表示 Host 结构完整，不表示已经定位到 device kernel，也不表示性能候选已经通过。

## 必须保存的证据

- raw serving fragments
- raw rank Host STRACE logs
- Simpler converted Host swimlanes
- merged Perfetto trace
- profile manifest
- source、build、模型、权重和 runtime identity
- rank/device mapping
- profile level 和窗口
- warmup 和 workload identity
- lost-record、overflow、异常和 flush 状态
- trace completeness summary
- 后续瓶颈假设和反证

不要根据 trace viewer 截图替代原始 JSON、manifest 或统计摘要。

## 开销隔离

profile 采集会增加文件写入、JSON 编码、锁和线程元数据、Worker 控制消息、verbose 事件开销，以及 native STRACE 转换和保存开销。

~~~text
profile run
  → 只用于诊断和提出假设

clean run
  → 关闭 profile 和 STRACE
  → 相同请求、状态、设备和统计合同
  → 正式性能结论
~~~

profile run 不能作为 TTFT、TPOT、ITL、吞吐或 goodput 的正式成绩。profile 期间的额外时间不能从结果中估算扣除。

## 归因前检查

- 请求数量和采样配置与 workload 合同一致。
- warmup 不在 measured window 内。
- serving trace 和 native trace 来自同一次运行。
- 所有预期 rank 都有明确覆盖状态。
- request 到 batch、batch 到 invocation 的关联可验证。
- mixed batch 有真实 row mapping。
- P/D、draft、verify、restore 已分开。
- clock domain、单位和 loss counter 已记录。
- Host wait 没有被标记为 device compute。
- profile 停止后所有 fragment 已 flush。

## 输出结论

每个瓶颈结论应包含 trace 和窗口身份、关联的 request、batch、invocation 和 rank、可观察到的时间区间、排除的反例、未知项和覆盖缺口、下一步最小实验，以及是否需要进入 serving 优化或 kernel 优化 skill。

profile trace 支持提出候选。只有 clean A/B、正确性、资源和完整服务合同都通过后，才能采用优化。
