---
id: "impl-pypto-optimization-entry"
kind: "implementation"
status: "complete"
evidence_level: "source-reviewed"
related: ["diag-kernel-bottleneck", "dom-kernels", "wf-pypto-optimization"]
tags: ["pypto", "jit", "compile", "kernel", "serving"]
---

# PyPTO 优化接入

## 接入前

核对当前 PyPTO API、`@pl.jit`/`@pl.program`/host/inline/incore 入口、shape specialization、compile config、target、dtype、layout、device、reference 和 runtime。使用真实任务入口，保留原始输入和状态。

## 接入中

把源码改动限定在任务允许的 Module。检查生成 IR、allocation、copy、event、launch geometry 和实际 runner 路径。涉及 extern、native primitive、resident input、dynamic shape 或 fallback 时，建立能力谓词、ABI、workspace、owner 和完成协议。

## 接入后

先跑原始正确性和受影响的边界，再关闭诊断配置做原始计时。编译成功、CPU probe 或 simulator 结果只作为局部证据，最终候选必须通过任务指定的 device/operator/serving 合同。
