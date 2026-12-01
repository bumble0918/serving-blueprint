# Serving Trace 与 Simpler Host STRACE 合并

## 两类输入

### Serving trace

serving trace 是服务进程、Engine、Scheduler、Worker 和输出处理产生的 Chrome trace。它应包含 request、scheduler、worker、runtime、sampling、state 和 output 类别。

pypto-serving 的 profiler 使用每个进程一个 JSONL fragment，停止后合并为 trace.json。这个文件是服务侧输入，不替代 native Host STRACE。

### Simpler Host STRACE

Simpler Host STRACE 来自同一次运行中的每个实际 rank。使用目标环境的官方 strace_timing --swimlane 转换器，保留真实 PID/TID lane、host monotonic 时间和微秒单位。

Host 视图默认关闭 Simpler device STRACE。含有 device clock 的记录不能直接放到 serving Host 时间轴。

## 合并流程

~~~text
serving trace
  + 每个 rank 的 run.log
  → Simpler host swimlane
  → 计算 serving duration window
  → 筛选实际重叠的 native Host spans
  → 保留完整 flow 起止事件
  → remap native PID 避免冲突
  → serving + native Host tracks
  → Perfetto trace
~~~

合并步骤：

1. 确认 serving 和 native 来源来自同一 workload run。
2. 检查两者使用 host monotonic 时间，时间单位为微秒。
3. 确认 serving trace 有有效 duration event。
4. 计算 serving trace 的开始和结束窗口。
5. 选择与窗口重叠的 native Host duration event。
6. 对窗口外的 flow event 只保留有完整起点和终点的 flow。
7. 将 native PID 映射到不与 serving PID 冲突的新 PID。
8. 保留 native process metadata，并记录原始 PID。
9. 输出 merged trace，不覆盖任一输入文件。
10. 保存源文件、manifest、筛选统计和 merge status。

## 完整性检查

~~~python
def validate_host_merge(serving, simpler, manifest):
    assert serving.has_duration_events()
    assert simpler.clock_domain == "host_monotonic"
    assert simpler.device_events == 0
    assert manifest.same_run(serving, simpler)
    assert manifest.expected_ranks.issubset(simpler.observed_ranks)
    assert serving.window.overlaps(simpler.duration_window)
    assert simpler.has_duration_events()
~~~

必须记录 expected rank 与 observed rank、source fragment 数量、每个 rank 的 duration event 数、被筛选和被排除的 event 数、丢失或 overflow 计数、flow 被保留或丢弃的数量、merge 输出事件数量和失败原因。

## 分析边界

- worker.run、runtime.wait 和 native Host span 可能包含设备执行等待。
- Host duration 不能作为纯 Host CPU 或 device pure compute。
- 多 rank duration 不能直接求和为端到端 step 时间。
- parent span 与 child span 不能直接相加。
- 没有 invocation identity 时，只能报告时间轴重叠，不能断言具体调用归因。
- device counter、chip swimlane、kernel 和 PMU 属于独立视图，不应伪造到 Host trace。

芯片级 swimlane 由 pypto-serving skill 的可选配置接线。通用 serving profile 只要求 Host trace 合并合同。
