# 后端迁移工作流

1. 冻结源后端、目标 PyPTO runtime、模型和请求语义。
2. 从任务提供的只读参考 module 建立算子、权重、状态、sampling、streaming 和调度映射表。
3. 先实现可逐层核对的最小路径，保留源后端参考输出。
4. 逐阶段验证权重加载、hidden state、logits、EOS、状态续接和流式输出。
5. 接入连续批处理、KV/prefix cache、P/D 模式和目标拓扑。
6. 建立目标服务 baseline 后转入 serving 优化工作流。
