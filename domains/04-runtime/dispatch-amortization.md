---
id: "opt-dispatch-amortization"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-runtime", "opt-compile-cache", "opt-persistent-metadata", "opt-dependency-scope"]
sources: ["https://github.com/hw-native-sys/pypto/blob/15b212fcb69fc5133a2b288fc2f07637653c1daa/docs/en/dev/06-persistent-l3.md", "https://github.com/hw-native-sys/simpler/blob/31f9e72ee6832cd198b77df18c1c305e7fd83676/docs/dfx/hbg-bind-phases.md"]
tags: ["runtime", "dispatch-amortization"]
---

# 程序与通信资源复用、图重放的能力边界

## 改动与适用

before 每步重复绑定、构图、分配通信域/上传常量；after 复用合法已准备程序和常驻资源，仅更新变化参数，减少真实可避免的 Host 工作。适用于重复小图且 bind/metadata/分配暴露在关键路径；设备计算主导、资源本已复用或变体很多时不能预设收益。

## 当前支持：分清三层

已编译产物缓存、prepared worker/通信域常驻、设备图 capture/replay 是不同机制。[Persistent L3：保留通信域而非图重放](https://github.com/hw-native-sys/pypto/blob/15b212fcb69fc5133a2b288fc2f07637653c1daa/docs/en/dev/06-persistent-l3.md) 明确 prepare(persistent=True) 保留生成 CommDomain，仍在提交线程同步构建 orchestration；不能把它描述成现成 graph replay。固定材料未证明通用设备图重放入口。已启用常驻路径就测 reset 和绑定；未启用可按以下步骤接入；无 replay 实现则保留该能力缺口，不虚构 replay=True。

## 使能与调节

先分解首次准备、每步构图/绑定、上传、域分配和 reset。将编译程序的 prepare(...) 与程序注册放到服务生命周期；审阅文档示例为 compiled.prepare(persistent=True)，不是 Worker.prepare，用同一 prepared worker 运行匹配平台/设备的编译程序；需要 P/D 多程序时按文档 extra_compiled 预注册。persistent=True 必须重生成支持 provider 的 artifacts，关闭时停止准入并排空句柄后释放域。

默认每次复用前恢复通信窗口零状态；reset 本身有同步复制和 Host staging 成本。仅程序明确管理所有信号/数据 epoch 时才考虑 reset_persistent_windows=False，并证明 stale signal 不被当作新完成。把权重常驻与变化 metadata 分开，静态镜像不自动感知 CPU 原址修改。

若未来引入真正 replay，需另证 capture 范围、静态地址/shape、动态参数更新、缓存失效和失败退出；先用有限 shape 变体、未命中 reference，不能由编译缓存推断 replay。

## 验证与退出

分别测冷准备、重复调用、reset 字节/时间和稳态 Host/设备 wall；覆盖两程序同名域、重复部署、异常与关服。验证通信窗口内容和跨 run epoch，不能只比输出一次。若 reset 抵消节省、内存越界或信号污染，恢复默认 prepare/reset 路径；记录 graph replay 尚未验证。

## 精确来源与缺口

上述 persistent 文档支撑接口与重用协议；[Host bind phases](https://github.com/hw-native-sys/simpler/blob/31f9e72ee6832cd198b77df18c1c305e7fd83676/docs/dfx/hbg-bind-phases.md) 用于分解重复工作。真实模型热路径是否使用 prepared worker、兼容二进制及 graph replay 支持仍需核查。
