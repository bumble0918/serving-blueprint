# 已有服务部署工作流

1. 读取输入 YAML 中的模型、runtime、设备和服务参数。
2. 验证模型目录、环境激活脚本、实际包版本、PyPTO pin、CANN 和设备分配。
3. 先运行配置预检，确认最终 CLI、拓扑、上下文、输出上限、队列、KV 和超时参数。
4. 复现服务启动、ready、普通请求、流式请求、停止和资源回收。首次启动要区分编译、worker 初始化、设备分配和 supervisor 重启。
5. 按任务合同运行短生成、状态、协议兼容、Prefix Cache 和容量检查。
6. 记录源码、权重、tokenizer、runtime、设备、配置和服务 PID 身份。
7. 将发现的问题转入 runtime diagnosis 或 serving optimization。
