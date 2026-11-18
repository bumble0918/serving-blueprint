---
id: "opt-buffer-lifetime"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-memory", "opt-persistent-metadata", "opt-memory-pooling", "opt-host-device-overlap"]
sources: ["https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/model/common/runner/buffer_set.py", "https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/model/common/runner/l3_dispatch.py"]
tags: ["memory", "buffer-lifetime"]
---

# 按生命周期与内容版本管理常驻、变化和临时 Buffer

## 改动与适用

before 重复上传权重，或把会原址变化的 CPU 输入标 static 后读到旧镜像；after 将分配、内容版本、可见性、在途读者和释放分开管理，常驻稳定数据，显式更新变化数据。适用于重复模型调用、缓存/metadata 混合；若已正确常驻且搬运不在关键路径，先不加缓存层。

## 支持与使能

[buffer_set.py：设备 buffer 解析与静态缓存](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/model/common/runner/buffer_set.py) 的 StaticDeviceTensor 在 resolve_l3_arg 中按 data_ptr/shape/dtype 缓存，cache_state 标识可变设备状态用途；不跟踪 CPU 内容。TransientDeviceTensor 表达临时上传。先列每个 runner 参数的权威数据位置和写者；已有静态路径仅用于在对应生命周期内内容稳定的输入，不能用同指针判定同内容。

## 具体改动

权重在 worker 初始化时上传并由 service 持有，request state/KV 由请求及在途 lease 持有，每步输入/输出由 step 持有。变化 Host 内容必须走真实更新/上传路径，或使用内容版本对应的新设备镜像；设备已修改的 state 不能被陈旧 Host 副本再次覆盖。shape/dtype/设备/程序身份变化时使相关绑定失效。

submit 后保留所有底层 Host 共享页、设备上传与输出引用，直到对应完成协议允许复用；消费者未读完的输出仍不可复用。取消只停止后续工作；超时/错误时若完成不明，隔离资源而非 finally free。关服先停止准入、排空句柄，再释放常驻对象。

## 调节与组合

统计每类重复上传、镜像命中、实际复制字节和峰值租约数，再决定常驻粒度；常驻过多会挤出 KV。与[持久 metadata](persistent-metadata.md)分工：本卡定义版本/寿命，后者定义小范围更新；与[内存池](memory-pooling.md)组合仍须遵守同一租约。

## 验证与退出

覆盖同指针内容改变、CPU allocator 地址复用、shape 变化、设备端 state 更新、延迟完成及关闭。比较所有输出/状态和未激活区，观测 H2D 字节、bind 时间、HBM/RSS 与 goodput。发现旧值、早释放或缓存成本抵消收益时失效镜像并恢复明确上传 reference，不能靠重复清零掩盖错误。

## 精确来源与缺口

固定 buffer_set.py 支撑静态键与标记语义；[l3_dispatch.py：内部提交与 wait 回收](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/model/common/runner/l3_dispatch.py) 的 PendingL3Dispatch.wait 支撑其临时上传回收。其他 runner 的实际更新入口和异常排空仍需独立核查，不泛化为统一 cache API。

## Forked L3 的共享内存前提

审阅版 Serving 的 buffer_set.py / resolve_l3_arg 要求传给 forked L3 worker 的 Host 共享 tensor 在 worker fork 前分配。先预分配所需 frame/snapshot，再启动 worker，运行中只复用；fork 后才新建 shared tensor 并不足够。增加帧或更换底层共享存储需按生命周期排空并重建相关 worker，不把普通 Python 新对象当作远端可读的新 buffer。此限制仅指该 L3 共享 Host 路径，不外推至所有上传 API。
