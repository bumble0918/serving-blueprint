# Profile Session 生命周期

## 配置

profile 配置由任务输入和启动命令提供。至少包括是否启用 profile、输出目录、profile level、workload 和 profile window、warmup 规则、预期 rank 数、运行环境和版本身份。

pypto-serving 的具体实现使用 --profile、--profile-output 和 --profile-level，并通过 /start_profile 和 /stop_profile 控制 HTTP 服务窗口。其它 serving 实现可以提供等价接口，但必须保持相同的 session 语义。

## 启动顺序

~~~text
读取配置
  → 创建输出目录
  → 清理旧 fragment 和 trace
  → 启动 serving 与 Worker
  → 模型初始化和 warmup
  → 开始 bounded profile window
  → 确认所有 Worker 已激活
~~~

profile window 应在模型初始化和 warmup 完成后开始。启动阶段的编译、权重装载和 cache 初始化可以单独记录，但不能混入正式请求窗口，除非任务合同明确要求。

每个进程将事件写入自己的 JSONL fragment。主进程记录 profile session 身份和配置，Worker 记录 process name、rank、device 和 activation acknowledgment。

## 停止顺序

~~~text
停止接收新请求
  → 等待窗口内请求和在途 step
  → stop Worker profile
  → 等待 Worker flush acknowledgment
  → stop serving recorder
  → 合并 fragments
  → 写 profile manifest 和 status
~~~

如果 workload 以取消结束，必须区分正常取消、超时取消和异常中止。停止 profile 不应直接杀死仍在使用执行缓冲的 Worker。

## 进程模型

每个进程独立创建 recorder。不要在 fork 前共享打开的文件、锁或 recorder 对象。进程启动后初始化 recorder，并使用真实 PID 生成 fragment 文件。

合并前至少核对 fragment 数量与预期进程数量、rank 和 PID/TID 映射、每个 fragment 是否有有效 duration event、是否有写入异常或丢失计数、Worker 是否确认 stop，以及 trace 是否被完整 flush。

## 伪代码

~~~python
session = ProfileSession(output_dir, levels={"e2e", "kernel"})
session.prepare()

try:
    service.start()
    service.warmup()
    session.start()
    service.run_bounded_workload()
finally:
    service.stop_admission()
    service.drain_or_cancel_owned_requests()
    session.stop_workers_and_flush()
    session.stop_serving_recorder()
    session.merge_fragments()
    session.write_manifest()
~~~

## 失败语义

| 失败 | 处理 |
| --- | --- |
| profile 未启用 | 任务不能声称产生 profile trace |
| Worker 未确认 start | 标记 session failed，不进入归因 |
| fragment 缺失 | 标记 partial，保留实际覆盖范围 |
| trace 为空 | 标记 failed |
| stop 超时 | 保留 raw evidence 和未完成状态 |
| merge 失败 | 不重建伪 trace，保留原始片段 |
| 业务请求失败 | 保存业务错误和 profile 事件，分别判断 |

profile failure 不改变业务异常的原始语义。业务成功也不代表 profile evidence 完整。
