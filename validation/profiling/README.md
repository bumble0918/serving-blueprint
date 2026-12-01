# Profiling 验证

profile 验证按 Serving Profile 设计和 Host trace 合并合同执行。使用 skills/opt-pypto-serving/serving-e2e-profiling/ 采集 serving trace 和 Simpler Host STRACE，再检查 raw fragments、manifest、窗口、rank/device 映射、request/batch/invocation 关联、clock domain、capture loss、parser 版本和清理状态。

profile 结果分为 complete、partial、invalid 和 failed。Host trace 不能证明 device pure compute。正式性能必须使用关闭 profile 和 STRACE 的 clean benchmark。结构检查通过不等于性能通过。
