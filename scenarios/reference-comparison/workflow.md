# 参考实现对比工作流

1. 固定 PyPTO、vLLM-Ascend 或 SGLang 的源码和 runtime 版本。
2. 确认模型、权重、tokenizer、拓扑、量化、输入输出长度、sampling、缓存和请求集合一致。
3. 分开记录正确性参考、初始服务 baseline 和外部性能对照。
4. 先检查请求有效性、实际 token、缓存状态、有效 batch 和错误分母。
5. 对比 TTFT、TPOT、ITL、吞吐、goodput、资源和状态行为。
6. 将差异转成可证伪的 serving 或 kernel 假设。
