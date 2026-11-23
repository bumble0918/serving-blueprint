---
id: "opt-quantization"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-model-execution", "opt-native-primitives", "opt-physical-layout", "opt-numerical-equivalence", "opt-attention-execution"]
sources: ["https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/deepseek_v4_flash_mtp/decode_optimization.md#freeze-the-deployment-contract-first", "https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/models/deepseek-v4/mtp.md#checkpoint-conversion", "https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/qwen3_14b/optimization.md#23-compressing-the-kv-cache-and-what-the-toolchain-forbids"]
tags: ["model-execution", "quantization", "w8a8", "kv-quantization", "quality"]
---

# 模型量化：权重、激活与 KV 的独立决策


## 改动对象与引入理由

改动前，权重和缓存用原始格式，投影读取宽数据；改动后，权重按已声明粒度存低位载荷和 scales，激活在相应算子前量化，KV 按独立编码写入与解码。三者不是一个开关：权重量化主要减权重流量/容量，激活量化需低精度算术支持，KV 量化节省随上下文增长的状态但会给 attention 加解码成本。先证实容量或带宽瓶颈，并明确可接受的模型质量变化。

## 支持检查与实施

从 checkpoint 的 dtype、scale 轴、zero-point、packing 和转换版本核对到 loader/weight_spec、runner ABI、kernel 的反量化与累加 dtype；任一环节不匹配就停止加载，不能按文件名猜 W8A8。先固定权重转换与质量基准，保留原 checkpoint；再接入原生低位 matmul，确定激活 scales 是静态校准还是动态逐 token。[DeepSeek Decode §0 Freeze the deployment contract first](https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/deepseek_v4_flash_mtp/decode_optimization.md#freeze-the-deployment-contract-first) 的案例是 INT8 权重、逐输出通道 FP32 scales、动态逐 token 激活量化，隐藏与部分状态保留 FP32；这不能推广为所有模型的格式。

修改 KV 时要同时改写入、历史读出、prefill/decode、page 字节计算、复制/offload 与 prefix 身份。packed 载荷必须明确 nibble 顺序和物理行距，不能只把 pool dtype 改小。调节量化粒度、保留高精度敏感层、解码 tile 与融合位置时，分别计 scales/metadata、packing、动态 amax 和解码 scratch；缓存字节减少不等于模型更快。已量化模型直接查是否重复 quant/dequant，以及 scale 被跨 tile 错误共享。

## 验证与退出

先做编码域、饱和、近零、异常值和极端 scales 的独立数值检查，再用真实权重/提示验证模型质量，长生成与长上下文还要检查误差累积；不能只用量化实现生成自己的 golden。服务侧报告容量、各阶段时间、TTFT/TPOT 和质量变化，比较相同被接纳负载。KV 或 activation 改格式须清空不兼容状态，不能热切后复用旧 prefix 页；质量退化或低位路径缺失时回退完整已验证格式。

## 来源与真实缺口

[MTP / Checkpoint Conversion](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/models/deepseek-v4/mtp.md#checkpoint-conversion) 支撑特定 checkpoint 的转换入口与隔离输出要求；[Qwen §2.3 Compressing the KV cache](https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/qwen3_14b/optimization.md#23-compressing-the-kv-cache-and-what-the-toolchain-forbids) 支撑 codebook、packing 与解码共用机制及历史约束，不能宣称该 KV 路径已在目标 serving runner 使能。目标格式质量与 A2/A3/A5 的实际低位支持须另核实。
