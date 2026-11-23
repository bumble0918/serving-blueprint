---
id: "opt-operator-dispatch"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-kernels", "opt-model-compilation", "opt-native-primitives", "opt-physical-layout", "opt-attention-execution"]
sources: ["https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/model/common/runner/buffer_set.py", "https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/model/common/runner/l3_dispatch.py", "https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/qwen3_14b/optimization.md#21-attention-four-in-house-shapes-then-a-vendor-kernel", "https://github.com/hw-native-sys/pypto/blob/15b212fcb69fc5133a2b288fc2f07637653c1daa/docs/en/user/execution/00-compile.md"]
tags: ["kernels", "operator-dispatch", "abi", "extern", "fallback"]
---

# 算子实现选择、能力分派与 ABI 接入


## 具体改动与价值

改动前，runner 固定调用一个kernel，遇到不匹配shape/layout时隐式reshape、cast或直接失败；改动后，按明确能力谓词选择已编译PyPTO、受支持extern或reference路径，并把转换成本计入分派决定。它适合有多个实现且性能范围不同的attention、GEMM、quant与sampling；只有一个正确实现时，先修ABI与支持拒绝，不能为了分派表虚构快路径。

## 支持检查与修改步骤

给每个实现登记模型/算子语义、target架构、dtype/量化编码、逻辑与物理shape、stride/alignment、valid extent、workspace、读写方向、alias与同步要求。区分“源码存在”“编译通过”“独立device正确”“runner实际命中”四种状态，未验者不标为生产候选。调用点从模型配置、batch、cache metadata生成能力key；只有满足全部前置条件才选该实现，未覆盖时使用已验证fallback或明确拒绝，不静默改mask/精度。

接入先核对位置参数顺序和output indices，再核cache、workspace和device ownership。[ordered_layer_args()、resolve_l3_arg()](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/model/common/runner/buffer_set.py) 给出按names取参数、缺失报错以及Static/TransientDeviceTensor的实际区别；CPU tensor还须在worker fork前共享。[_run_l3()、_submit_l3()、PendingL3Dispatch](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/model/common/runner/l3_dispatch.py) 则要求异步transient uploads由pending handle持有到wait回收，不能以submit返回当输出完成。

extern也要纳入源/构建身份、平台与公共rounding，workspace与metadata不可在在途调用间复用。若转换layout后才可调用候选，记录转换前后生命周期并在完整算子计时，不能只比较kernel本体。变更mutable weight或cache格式时同步失效上传/编译/状态身份，不应把旧pointer命中当内容一致的保证。

## 调节、验证与退出

先用显式规则匹配少量shape范围，测真实流量下的命中、fallback、转换字节、workspace峰值、bind/dispatch和完整模型时间；不能根据单次probe直接在线随机选择实现。边界测试覆盖非连续stride、tail、空/最大shape、错误dtype、alias输入输出、cache重用与请求取消；分别验证路由谓词和被路由执行结果。fallback必须保持同样数学、mask和状态格式，不满足时应接纳前拒绝；正在执行的callable与workspace等最后消费者后再撤销。

## 来源与证据范围

[Qwen §2.1 Attention](https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/qwen3_14b/optimization.md#21-attention-four-in-house-shapes-then-a-vendor-kernel) 支撑通过`pl.jit.extern`接外部attention、直接兼容布局及局部性能持平的事实；[Compiling / JITFunction.compile、Edge Cases](https://github.com/hw-native-sys/pypto/blob/15b212fcb69fc5133a2b288fc2f07637653c1daa/docs/en/user/execution/00-compile.md) 支撑CompiledProgram元数据与平台匹配。本卡能力表/路由是待适配设计，不宣称存在通用自动分派器或源pin兼容组合。
