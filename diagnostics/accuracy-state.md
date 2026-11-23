---
id: "diag-accuracy-state"
kind: "diagnostic"
status: "complete"
evidence_level: "source-reviewed"
related: ["scn-serving-optimization", "dom-state", "wf-baseline-acceptance"]
tags: ["accuracy", "state", "rollback", "sampling", "cache"]
---

# Serving 正确性与状态诊断

## 检查范围

确认 checkpoint、config、tokenizer、runtime、topology、实际 PyPTO 执行、batch、mixed P/D、chunk continuation、position/mask、page/refcount、prefix、取消、slot reuse、普通/SSE、usage、EOS、sampling 和 speculative state。

## 诊断方法

短生成只作为 smoke test。出现乱码、低分、batch 差异或状态失败时，选择独立 CPU probe、FP32/FP64 数学控制、同题 reference 或 bounded tensor/state probe，定位 mapping、transpose、state、shape arithmetic、precision 和模型限制。

数值 oracle、容差、数据集、template、输出预算和答案提取器属于任务合同。不能从候选输出生成 golden，也不能为了性能修改门槛。
