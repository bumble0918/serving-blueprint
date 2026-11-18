---
id: "opt-persistent-metadata"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-memory", "opt-host-device-overlap", "opt-buffer-lifetime", "impl-resident-buffers"]
sources: ["https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/model/common/runner/buffer_set.py", "https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/model/common/runner/l3_dispatch.py"]
tags: ["memory", "persistent-metadata"]
---

# 持久化 Metadata 与脏区更新

## 改动与适用

before 每 step 重建并上传容量级页表、长度、位置和索引；after 预分配稳定表，只更新真正变化行/区间并提交不可变 step 视图。适用于 prepare 时间随容量而非有效请求增长；表很小或复制启动成本大于字节节省时，可保留整表更新。

## 支持状态与入口

[buffer_set.py：设备 buffer 解析与静态缓存](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/model/common/runner/buffer_set.py) 提供 shared_empty、copy_shared、StaticDeviceTensor 等基础设施，但没有证明已有通用脏区协议。先定位 Host 表构造与 resolver，核对 dtype、physical stride、有效行、上传和设备读者。已有持久表却未启用时接入 runner；无实现要补表 owner、内容版本/dirty 集和真实设备更新，不只加 static 标记。

## 改动步骤

1. 分离容量、有效长度和变化字段，按加入/退出、页分配、token frontier 推进更新对应行。初始化和失效值要明确，不能让旧请求残留页号成为新请求输入。
2. Host 修改共享页与设备镜像是两件事。逐段更新要接到目标 backend 真正的 copy/可见性路径；若只能整表上传，先减少 Host 重建并记录未解决的传输成本。
3. 每步捕获表版本和请求映射；有在途读者时用独立 frame 或写时复制，禁止覆写同一表后期待旧图仍见旧值。dirty 清除必须在对应更新被接受/完成后，不在发起前丢失重试信息。
4. 高频相邻 dirty 区可合并，扫描/多次小复制的 CPU 和启动代价要与整表复制比较；稀疏模式不应为了少字节制造更多 dispatch。

## 调节与验证

有限比较整表、按行和合并区间更新，分别记录 prepare、更新次数/字节、submit 与设备 wall。覆盖无变化、全变化、A→B swap、容量缩小再增长、取消复用、延迟旧 step 与错误重试；逐字段比较设备实际消费值和 reference，而非只看 Host 表。

## 退出与精确来源

若 dirty 追踪成本高、frame 占用越界或可见性不确定，恢复整表更新并排空旧读者。固定 buffer_set.py 的 copy_shared/resolve_l3_arg 支撑共享内存与静态缓存边界；[l3_dispatch.py：内部提交与 wait 回收](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/model/common/runner/l3_dispatch.py) 支撑 step 上传寿命。脏区上传/版本发布协议属于待实现候选，不能据基础 API 存在声称已启用。

## Forked L3 的共享内存前提

审阅版 Serving 的 buffer_set.py / resolve_l3_arg 要求传给 forked L3 worker 的 Host 共享 tensor 在 worker fork 前分配。先预分配所需 frame/snapshot，再启动 worker，运行中只复用；fork 后才新建 shared tensor 并不足够。增加帧或更换底层共享存储需按生命周期排空并重建相关 worker，不把普通 Python 新对象当作远端可读的新 buffer。此限制仅指该 L3 共享 Host 路径，不外推至所有上传 API。
