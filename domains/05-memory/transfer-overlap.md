---
id: "opt-transfer-overlap"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-memory", "opt-host-device-overlap", "opt-buffer-lifetime", "opt-tiered-state", "opt-comm-overlap"]
sources: ["https://github.com/hw-native-sys/simpler/blob/31f9e72ee6832cd198b77df18c1c305e7fd83676/docs/user/reference/python-api.md", "https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/model/common/runner/l3_dispatch.py"]
tags: ["memory", "transfer-overlap"]
---

# 有界传输、预取与计算重叠

## 改动与适用

before H2D/D2H 或 state 迁移阻塞关键路径；after 在独立计算期间提前传输下一块数据，使用明确完成依赖和有界缓冲。与 Host 准备流水不同，本卡目标是传输引擎/通道；若目标 backend 复制本来同步、无独立工作或内存带宽已饱和，不能仅换成 async 名称宣称重叠。

## 支持状态

固定 runtime/serving 有上传与完成管理，但材料没有证明任意 copy 可异步、与 kernel 独立或在目标拓扑重叠。先从真实时间线辨认 copy 的调用、返回、完成和消费者开始；已有异步未接依赖要补接线，缺能力则保持同步并明确实现前提。共享 Host 内存不等于 pinned/DMA 异步能力。

## 使能步骤

按块建立 buffer lease：生产者填充→传输接受→传输完成/可见→计算消费→最后读者结束→复用。先两块逻辑 buffer 交替，实际帧数以 runtime 容量验证；源 Host 页、目标设备页及相关 metadata 在完成前都保持。消费必须依赖真实 copy 完成，不能仅等 Python enqueue 返回。

先选择确定可预知的输入或只读数据；依赖当前 token 的数据无法无条件提前产生。state offload/restore 需保留 request/frontier 身份、旧版本与失败隔离；D2H 输出在完成发布前不可被 CPU 使用。取消后取消未来预取，但仍排空已接受操作。

## 调节与组合

有限扫描块大小、预取距离、并发传输数与缓冲预算，记录启动开销和 HBM/总线/网络争用。与 kernel 内 MTE 流水区分计时；更多传输可能延慢本来关键的计算。与[tiered state](../06-state/tiered-state.md)组合时统计没被使用的预取，不能只报命中收益。

## 验证、退出与来源

覆盖尾块、短请求、慢 copy、取消、失败与缓冲早复用；时间线证明 copy 和独立计算确实重叠，再测 E2E 与峰值内存。若只是把等待转移到消费者、资源越界或可见性不明，排空后恢复同步 copy。[Simpler Python API：buffer/worker 的实际边界](https://github.com/hw-native-sys/simpler/blob/31f9e72ee6832cd198b77df18c1c305e7fd83676/docs/user/reference/python-api.md) 与 [l3_dispatch.py：内部提交与 wait 回收](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/model/common/runner/l3_dispatch.py) 支撑资源接口/回收背景，未证明通用异步 copy 能力；目标复制接口、通道和设备探针仍为缺口。
