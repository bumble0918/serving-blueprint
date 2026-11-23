---
id: "diag-compile-runtime"
kind: "diagnostic"
status: "complete"
evidence_level: "source-reviewed"
related: ["diag-kernel-bottleneck", "dom-compilation", "dom-kernels"]
tags: ["compile", "runtime", "capacity", "dependency", "buffer"]
---

# 编译和 Runtime 资源诊断

## 适用现象

编译失败、重复 dispatch 后失败、heap 或 dependency capacity 不足、长 retirement tail、WAR/reuse wait、依赖边过多、生成代码与意图不符或 device timeout。

## 检查顺序

1. 记录实际 PyPTO、Simpler、PTOAS、Python、硬件、shape、dtype、compile options 和 source revision。
2. 找到第一个编译、容量、依赖或完成错误，不能只看最后的空输出断言。
3. 比较 IR、physical allocation、copy、event、launch geometry、ring heap、task slot、dependency entry、TensorMap 和 DFX overhead。
4. 区分语义 data edge、transitive edge、creator/lifetime edge、reuse hazard 和真实 device dependency。
5. 只选择与证据匹配的 compiler buffer、dependency、scratch、runtime capacity 或 task granularity 方法。

## 输出

保留原始日志、生成物、资源峰值、容量分母、失败 invocation、恢复结果和候选的资源变化。编译成功、模拟器通过或某个容量上限改变都不能单独证明性能收益。
