---
id: "opt-device-sampling"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-model-execution", "opt-speculative-length"]
sources: ["https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/serving/sampling/capabilities.py", "https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/qwen3_14b/optimization.md#22-sampling-host--device-then-approximate--exact"]
tags: ["model-execution", "sampling", "logits", "host-device-transfer"]
---

# 设备采样与最小结果回读


## 具体改动与引入条件

改动前，runner 每步把完整 logits 拷回 Host，CPU 做采样，再上传 token 或 embedding；改动后，设备完成受支持的 logits 处理、选择和下一步 embedding，只回读已提交 token、结束标记及合同要求的统计。大词表短 decode 中，这可能删去步间往返；若客户端需要完整 logprobs，或该执行器早已设备采样，先量回读字节和依赖，不能再次把它算作收益。

## 检查、使能与调节

先沿模型 executor → runner → sampler 查看实际路径，把 greedy、temperature、top-k/top-p、惩罚项、最小生成长度和 stop mask 分别列成能力表。[sampling_capabilities()](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/serving/sampling/capabilities.py) 的固定源码只声明 stop-mask/min-token 路由：DSpark 两阶段设备 mask，V4 MTP fused sampler 尚不接受 stop-token mask，开启投机时不承诺 honor_min_tokens；这不是所有采样算法已支持的证明。

实现时先迁移 greedy 并保持真实词表边界，padding logits 必须排除，argmax 并列按 reference 的 token-ID 规则处理；随后按需求逐项接随机采样，保存逐请求 RNG 流，不能用 batch 行号当永久随机状态。top-k 不能以每小块固定少量候选冒充精确算法：每组保留全局 k 个候选再合并才有包含性依据。输出处理与设备状态提交应分开，完成句或取消请求不能继续消耗随机数或写入复用槽。若需 logprobs，设备收集指定 token/候选后回读，明确截断语义。

## 验证、成本与退出

比较完整 logits→采样→下一步输入的时间线、D2H/H2D 字节、TPOT 和服务延迟；设备 sort/merge、候选缓冲与额外同步可能抵消回读节约。用真实词表尾部、全部相等值、top-k 集中在一个分组、极小概率与请求重排测试；随机路径按冻结的分布合同验证，不能强求不同 RNG 实现逐 token 相等。出现不支持的惩罚/停止组合时在接纳阶段拒绝或路由到已验证 Host 路径；切换不可重复提交 token 或改变 RNG epoch。

## 来源与证据范围

[Qwen 优化案例 §2.2 Sampling](https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/qwen3_14b/optimization.md#22-sampling-host--device-then-approximate--exact) 支撑 Host→Device 边界迁移、真实词表和精确 top-k 反例；其中历史端到端结果属于该模型案例，不能移植成本卡收益。[sampling_capabilities()](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/serving/sampling/capabilities.py) 只支撑当前执行器的已声明采样约束。本卡是目标 runner 改造假设，未执行设备验证。
