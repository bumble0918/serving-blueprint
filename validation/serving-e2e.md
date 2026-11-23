---
id: "val-serving-e2e"
kind: "validation"
status: "complete"
evidence_level: "source-reviewed"
related: ["wf-pypto-optimization", "diag-pypto-serving-profiling", "scn-serving-optimization"]
tags: ["serving", "ttft", "tpot", "accuracy", "delivery"]
---

# Serving 端到端验收

验证顺序由任务合同决定，通常包括环境和源码身份、状态/短生成、vLLM-Ascend 或指定 baseline、正式 TTFT/TPOT/throughput、数据集准确率、独立部署和资源清理。

双方冻结相同 checkpoint、请求矩阵、sampling、SSE、prefix policy、warmup、请求数、重复次数、统计量、拓扑和资源。验证普通/SSE、batch、mixed P/D、chunk、prefix、取消、speculative、状态隔离、错误和停止清理。

Host profile、device timing、kernel/PMU 和 dataset score 分别记录。局部 operator 加速需要回到完整 serving 请求重新测量，不能直接写成 TTFT/TPOT 收益。
