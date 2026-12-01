# L3 DistributedWorker

L3 `DistributedWorker` 将已编译程序和实参交给一组设备执行。Serving Worker 负责接收服务侧命令并调用 Executor，ModelRunner 持有 L3 Worker 和该 Worker 上的内存句柄。Runner 可以让多个 callable 复用一个常驻 Worker，只要它们的部署配置与设备组相容。

## 把拓扑绑定到程序和缓冲

- 显式记录 rank 顺序、设备 ID、各程序参与的 rank 组，以及权重分片和 cache 分区的对应关系。多 rank 的参数按实际编译布局绑定。
- 服务级 DP 副本各自拥有执行组。模型内 DP、TP、EP 可以占用同一批 rank，由程序的分布式配置确定。启动时比对有效 rank 数、分组和权重切分。
- 对共享执行组，核对参与 rank 是否以一致次序进入需要通信的程序。需要更换 rank 组时重新建立匹配的 Worker 和常驻资源。

## 初始化次序

1. 根据目标入口准备 callable 集合和执行配置。
2. 对通过 fork 继承共享内存的 Worker，在子进程启动前准备固定 host 输入、输出和元数据缓冲。生命周期与参数绑定见 [TaskArgs 与缓冲](task-args-and-buffers.md)。
3. 创建或启动匹配版本的 `DistributedWorker`，绑定编译产物和 rank 布局。允许惰性启动时，也要在首次进入 runtime 前完成共享内存准备。
4. 通过该 Worker 上传权重，分配常驻 device cache、状态和临时缓冲。将句柄绑定到 Worker 实例和设备组。
5. 校验一次真实前向的 ABI 和结果，随后向服务侧报告已就绪及实际 cache 容量。

## 同步执行与关闭

`worker.run(compiled, *args, config=run_config)` 表示一次同步下发。Runner 在成功返回后读取约定的有效结果并释放本步临时上传。编译产物、驻留权重、缓存池和可复用缓冲跨步持有。

需要重启或关闭时，先停止接收新下发，再处理已接受的任务和结果消费者。确认最后一次访问结束后回收临时与常驻资源，关闭 Worker，并清除指向旧实例的参数和句柄。遇到故障时按 runtime 的完成语义判断哪些引用可以回收。完成未知的任务由受影响的 Worker 隔离和清理。异步提交和完成回收见 [设备异步下发](async-dispatch.md)。
