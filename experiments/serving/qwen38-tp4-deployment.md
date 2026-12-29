# Qwen3.8-27B TP4 部署环境复现

## 适用范围

这是 Qwen3.8-27B、910B3、BF16、TP4/DP1/EP1 服务的具体部署案例。它用于说明如何记录环境和启动边界，不能直接作为其他模型或硬件的默认配置。

## 环境身份

部署记录至少包含：

- Qwen3.8-27B 权重目录、config、tokenizer 和权重分片。
- CANN 版本和安装路径。
- Python 解释器及其 `pip` 路径。
- PyPTO 完整 commit、Simpler 版本、PTOAS 版本和 PTO-ISA 来源。
- 服务源码提交、启动脚本、YAML 配置和物理设备编号。
- TP、DP、EP、上下文、KV 页、最大活动请求数和批 token 预算。

一次实际环境中，PyPTO 源码 pin 为 `98752784548b777b2377a9084411c3716eb341d6`，PTOAS 为 `0.65`。这些值属于该实验身份，复现时需要重新核对本地环境。

## 启动预检

启动前先验证：

1. `python` 和 `python -m pip` 指向同一 serving 环境。
2. `pypto` 从期望源码或安装位置导入。
3. `simpler` 和 `ptoas` 从期望环境导入。
4. 模型目录可读且 tokenizer 可以离线加载。
5. 物理设备数量与 TP×DP 一致且没有重复。
6. `--check-config` 能打印最终配置并且不加载权重。
7. `/health` 返回的 PID、设备、上下文和输出上限与启动配置一致。

TP4 使用物理设备 ID 时，需要确认设备可见性变量不会把物理编号重新映射。服务入口、supervisor 和验证器应使用同一套设备分配规则。

## 首次启动和失败归因

首次启动通常包含模型加载、算子编译、运行时代码上传和设备初始化。端口未监听时，应先区分以下状态：

- 仍在编译或上传运行时代码。
- worker 已启动但 engine 尚未 ready。
- 设备内存分配失败。
- 权重、tokenizer 或 runtime 版本不匹配。
- supervisor 正在按策略重启。

出现 `malloc failed` 时，需要同时保存 `npu-smi`、服务进程树、启动参数、HBM 读数和最后一个完整 traceback。仅凭端口拒绝不能判断是容量不足还是启动仍在进行。

## 验证边界

短上下文配置适合验证启动、普通响应、SSE、Prefix Cache 和 metrics 字段。128K 或 256K 配置需要单独验证 HBM、KV 容量、长 Prefill、长稳和最大上下文边界。低上下文服务启动通过不能替代长上下文容量验收。

设备测试完成后，需要确认 supervisor、Uvicorn worker、runtime 子进程、端口和设备 HBM 均已释放。保留原始启动日志和最终 `/health`、`/metrics` 响应。
