---
id: "impl-simpler-host-trace-capture"
kind: "implementation"
status: "complete"
evidence_level: "source-reviewed"
related: ["diag-pypto-serving-profiling", "wf-pypto-optimization"]
tags: ["simpler", "strace", "host", "chrome", "trace"]
---

# Simpler Host Trace 采集

## Host view

读取当前 Simpler revision 的 parser、字段、单位和 output sink。host-only view 使用 host monotonic，关闭 device STRACE，保留每个实际 rank 的 PID/TID、invocation、handle 和原始文件。不要把 virtual lane 或独立归零的时间当原始 Host 时间。

## 合并

serving 端使用显式 profile，native 端使用 raw Host STRACE 或可信 converter 的 Host swimlane。准备 manifest、role、rank map、window、clock domain、capture validation 和 mapping evidence，再运行 `scripts/render_serving_strace.py`。

## 关闭和失败

正常、异常、取消和 SIGTERM 都要 flush/close。丢失、overflow、没有 worker span、缺 rank、时钟冲突和 parser failure 必须保留为诊断失败，不填零或拼接其他运行。
