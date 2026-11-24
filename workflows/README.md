# 工作流

本目录存放跨多个目录的操作链路，例如生成后验证、profiling 到优化、部署到基线、版本升级回归和交付。

工作流组织步骤，不复制场景或优化卡正文。

PyPTO 任务优先使用 [服务与 kernel 优化工作流](pypto-optimization.md)，operator 细节使用 [Kernel 优化链路](kernel-optimization.md)。工作流的每个阶段都要回到对应的 scenario、diagnostics、domains、implementations 和 validation。

Serving 性能测评总入口：[Serving benchmark 工作流](serving-benchmark.md)。其阶段方法按需读取 `references/serving-benchmark/`，并回到对应的 scenario、diagnostics、implementations 和 validation。
