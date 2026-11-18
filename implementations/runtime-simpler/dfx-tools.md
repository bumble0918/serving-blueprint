---
id: "impl-dfx"
kind: "implementation"
status: "linked"
evidence_level: "source-reviewed"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["diag-decode-idle", "diag-device-path"]
sources: ["references/source-registry.md#src-simpler", "references/source-registry.md#src-shared-skills", "references/source-registry.md#src-serving"]
tags: ["runtime-simpler"]
---

# Runtime DFX 与 bind 分解

## 已有机制与实施边界

优先复用 strace_timing、critical_path、deps_viewer、scope_stats 和 hbg-bind-phases，按假设选择最小扰动工具。命令与输出约束读固定版本技能，不重写热路径日志。

## 使用与缺口

先读取关联来源匹配版本；未给出完整接线和运行验证的内容保持 linked。改变数据生命周期、ABI 或同步需独立回归。

## 与服务端到端诊断的关系

端到端 profiling skill 负责请求关联、采集适配与证据合同；本页来源中的 DFX 工具提供 runtime/device 层片段。核对当前安装版本的时钟、单次执行/状态副作用、跨进程输出与清理，不把 host STRACE 当设备执行时间。跨域缺校准时保留分离视图。
