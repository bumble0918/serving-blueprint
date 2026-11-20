# 优化领域

本目录存放优化卡片，按 runtime、调度、状态、模型执行、编译、kernel、通信等领域组织。

优化卡应说明适用条件、候选动作、代价、正确性风险、预期影响和验收方式。

PyPTO kernel 卡集中在 [09-kernels](09-kernels/README.md)，通信和跨 rank 卡集中在 `10-parallel-comm/`。服务级调度、runtime、内存、状态、模型执行和编译卡沿现有编号目录组织。Agent 先读取诊断，再选择一张领域卡，不能仅凭卡片标题启用候选。
