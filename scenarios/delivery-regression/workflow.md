# 交付和回归工作流

1. 冻结最终生产源码、配置、模型、权重摘要、tokenizer、runtime、设备和验证器身份。所有验收证据绑定同一最终制品。
2. 核对 `serving_manifest.yaml` 与输入的必需功能，验证 CLI、生命周期、API、metrics、状态、EOS、取消和错误回收。覆盖输入指定的 pure prefill、pure decode、mixed batch 或 separate P/D 入口。按独立交付白名单打包时，从包外传入 manifest。[Serving 特性验证](../../validation/serving/README.md)
3. 按输入运行性能对照、容量和完整数据集准确率验收。完整数据集必须达到输入的准确率门槛。
4. 将服务包复制到无源码独立目录，按输入指定的 runtime 和权重重放。
5. 验证启动、普通和流式请求、并发、停止和资源回收。
6. 用交付验证器核对目录白名单、运行栈 pin、隔离重放和同一制品证据，生成 `evidence/final/summary.json`。[交付验证](../../validation/delivery/README.md)
7. 根据汇总和原始证据生成可复算的中文离线 HTML 报告。
8. 在 `feedback/` 记录最终决定。验收项尚未通过时记录实际状态、证据和恢复动作。经过审阅的通用经验保存到 `experiments/`。
