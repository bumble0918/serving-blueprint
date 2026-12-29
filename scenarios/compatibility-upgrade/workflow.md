# 兼容性升级工作流

1. 固定升级前源码、权重、tokenizer、runtime、工具链、设备和服务合同。
2. 分层核对 Python、Torch、PyPTO、Simpler、PTOAS、ISA、CANN 和 vLLM-Ascend 的实际 import 路径、版本和 commit。
3. 运行加载、短生成、状态、普通/流式请求、OpenAI/Anthropic 适配、工具历史和资源回收 baseline。
4. 比较编译产物、shape、注册、通信、特殊 token、chat template 和设备行为。
5. 对受影响性能点做同合同复测，并分别记录 client concurrency、effective batch、KV capacity 和错误计数。
6. 记录兼容性通过项、回归项和需要重新验证的范围。协议字段兼容通过不能替代真实 Agent 闭环证据。
