---
id: "opt-artifact-identity"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["opt-compile-cache", "opt-weight-loading", "opt-platform-health", "opt-fault-recovery"]
sources: ["https://github.com/hw-native-sys/pypto/blob/15b212fcb69fc5133a2b288fc2f07637653c1daa/docs/en/dev/08-artifact-identity.md", "https://github.com/hw-native-sys/pypto/blob/15b212fcb69fc5133a2b288fc2f07637653c1daa/docs/en/dev/09-artifact-store.md", "https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/jit-cache.md"]
tags: ["delivery", "identity", "artifact", "rollback"]
---

# 绑定制品身份并交付可复现、可回退的服务


## 具体改动与作用

把依赖工作目录名称/浮动分支的“快版本”，改为源码、配置、模型和加载二进制均可追溯的不可变候选；独立部署确认仍有相同质量与服务收益。
这是避免误测旧二进制、错误缓存和无法交付优化的控制机制，不直接降低 kernel 时间。
适用于生成式开发、频繁改 kernel、编译缓存和多团队交付。

## 身份与当前支持检查

列实际 import 路径、native so、PTOAS/CANN/驱动与固件、模型/adapter/tokenizer、源码 dirty diff、构建配置及 shape/topology。
commit 只标识 clean tracked 内容；有 dirty/额外文件、外置库或工具链原址替换时需记录具体内容摘要，版本字符串不能代替字节身份。
目标栈若已有 artifact/cache manifest，应复用已验证入口而非再造另一套互不一致的 key。

## 使能与交付步骤

1. 在候选构建前冻结任务合同与 reference，记录独立 verifier 和知识库 commit；不让候选修改自己的判定器。
2. 用 actual loaded 路径和产物摘要检查 source→generated IR→binary→runner 的链条，记录生成选项及环境；仅目录名一致不够。
3. 将权重打包、shape variants、拓扑、scale/layout 和依赖 pin 绑定 manifest；缺 identity 时不静默用 UNKNOWN 共享 key。
4. 在干净进程/独立服务目录加载候选，确认没有意外 import 开发目录或拾取旧 kernel；同步记录原始测量与错误。
5. 版本化路由/部署到候选，保留原制品与配置；回退停止准入、排空旧请求，再恢复 reference，cache/state 格式变化需隔离旧状态。

## 验证与退出

改变一项源码、shape、工具链或模型配置，验证复用/失效符合 manifest；测试损坏、缺失、只读缓存与构建失败。
独立服务比较正确性、SLO goodput、尾延迟、资源和启动代价；开发目录局部获益但独立部署无收益则不晋级。
若二进制或模型身份无法确定，结论为未决，不把无法复现归因于优化机制无效；保留失败上下文供追查。

## 精确来源与边界

- [PyPTO Artifact Identity](https://github.com/hw-native-sys/pypto/blob/15b212fcb69fc5133a2b288fc2f07637653c1daa/docs/en/dev/08-artifact-identity.md)：“Typed records”“Installation inventories and missing evidence”区分实际内容、verified revision 和自报版本。
- [Immutable Artifact Store](https://github.com/hw-native-sys/pypto/blob/15b212fcb69fc5133a2b288fc2f07637653c1daa/docs/en/dev/09-artifact-store.md)：“Adapter contract”“Layout and validation”“Explicit runtime adapter”界定打包、验证与执行适配责任。
- [Serving JIT Cache](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/jit-cache.md)：实际 Serving 继承 PyPTO 缓存，而非另有一套 serving load/store。
没有做二进制加载或独立设备复验；本卡不能作为制品可信或性能已通过的证明。
