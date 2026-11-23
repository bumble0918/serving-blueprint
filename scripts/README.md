# 证据处理脚本

这些脚本属于根 Skill 的可选资源。它们处理诊断证据，不替代正确性、性能或交付验收。

- `trace_recorder.py` 提供只使用 Python 标准库的 Host monotonic JSONL 录制器。
- `trace_tools.py` 合并 Chrome/Host STRACE、校验时钟和关联字段，并生成结构摘要。
- `render_serving_strace.py` 将 serving profile 和各 rank 的 Host STRACE 渲染为同一泳道。
- `compare_results.py` 比较带完整上下文和原始样本的 JSON baseline/candidate 记录。

运行脚本时保留输入、输出、命令、版本和退出状态。诊断脚本产生的报告不能直接作为正式性能通过证据。
