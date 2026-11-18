---
id: "opt-weight-loading"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["opt-artifact-identity", "opt-warmup-cache", "opt-memory-pooling", "opt-autoscaling"]
sources: ["https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/weight-staging.md", "https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/model-integration.md"]
tags: ["delivery", "weights", "packing", "startup"]
---

# 权重按需读取、预打包和有界并行加载


## 具体改动与触发

把“完整 checkpoint 一次读入→逐层转换→拼接另一份全模型→上传”的路径改为按 layer/shard 读取，直接写入最终布局 slab；重复部署再考虑预打包制品。
适用于 readiness 被 IO、布局转换或 Host 内存峰值主导。服务已常驻且只优化稳态时，该卡主要改善启动与弹性成本，不应混入 decode 分数。

## 当前支持与使能

先量 file read、pack、stack、H2D、compile、warmup 各阶段和 Host/HBM 峰值，区分冷文件缓存与热缓存。
Serving 已有共享 staging 组件，但新模型需提供权重名、规则顺序、stack group、dtype/layout、rank placement 和上传合同；不能给任意 checkpoint 打一个通用 packed 标记就加载。

## 如何改

1. 用 tensor name→checkpoint shard 索引，仅加载当前需要的层；同 shard 的读取合并，避免每个小 tensor 重新打开文件。
2. 先依据一个模板层确定最终 slab 形状与偏移，预分配目标，pack 时直接写 destination view；释放每层 raw 与临时转换，去掉最终 concat 的第二份全模型。
3. 用有界 pipeline 重叠读/转换/上传，增加 workers 前计算每个 live layer 的峰值；避免并行加速同时触发 Host swap 或设备 OOM。
4. 若要持久预打包，manifest 固定 checkpoint 内容、规则顺序、模型配置、TP/EP 切分、物理 layout/scale 和编译 ABI；缺项不复用，布局转换不是纯文件格式改名。
5. 上传完成前保留 Host 源；发布 ready 前确保所有权重和必须状态已初始化且可见。

## 调节、验证与退出

调 layer workers、预取深度和 IO 批量，分别测真实冷/热存储及多副本并发启动；不要靠预热操作系统页缓存冒充冷启动改善。
校验 fresh-pack 与 prepacked 的 shape/dtype/order/bytes、tie embedding、可选分支默认值、每 rank shard 与未激活 padding；改一层只应影响其目标切片。
对照 readiness、Host/HBM 峰值、启动失败和首请求质量；稳态也需确认布局没有增加每步转置/转换。
任何身份/内容不一致回原始读取/打包；保留可重建 reference，不覆盖旧制品。

## 精确来源与边界

- [Serving Weight Staging](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/weight-staging.md)：“Loading Flow”“Rule and Layout Contracts”“Validation”列 LazySafetensorsStore、pack_layer、StackGroup、StagingPolicy 和完整 destination 义务。
- [Serving 模型接入](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/model-integration.md)：模型提供权重规则/Runner 的入口。
本卡不宣称新模型已有 sidecar 格式或所有 raw tensor 已及时释放；需检查实际是否调用 stage_and_release 等目标路径。
