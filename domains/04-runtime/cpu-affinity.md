---
id: "opt-cpu-affinity"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-runtime", "opt-tokenization-pool", "opt-platform-health"]
sources: ["https://docs.kernel.org/admin-guide/cgroup-v2.html", "https://man7.org/linux/man-pages/man2/sched_setaffinity.2.html", "https://man7.org/linux/man-pages/man2/set_mempolicy.2.html"]
tags: ["runtime", "cpu", "numa", "affinity"]
---

# Host 线程、CPU/NUMA 资源与亲和

## 改动与适用

before API、tokenizer、采样、runtime 与通信线程在受限 CPU 上过度订阅/迁移，远端页访问增加抖动；after 依据真实 cpuset、拓扑和工作职责限制并发，试验 CPU/NUMA 亲和。只在 Host 调度等待、迁移/争用或内存局部性有证据时引入；设备已满或绑核将热点挤在少数 CPU 上时可能退化。

## 支持状态与使能

这是 Linux 部署机制，不是已证明存在的 PyPTO 配置。先列进程/线程角色、容器允许 CPU/内存节点与 CPU quota，再定位设备/网络对应的物理拓扑；宿主机 CPU 总数不能当可用并发。已有亲和需读回实际 mask，不能仅信启动参数；无配置时在服务启动/worker 创建处使用部署层已有的 cpuset/affinity 设施，并保留原策略。

## 调节动作

把并发预算分给 API/调度、CPU 准备和 runtime，先减少不必要线程，再以有限几组布局试验。亲和是每线程属性，新增线程/进程的继承和实际 mask 要核查。NUMA 内存策略影响新分配页，固定共享输入/池的首次分配和触达位置；不能把改变 CPU mask 当作旧页已迁移。跨节点共享大对象时也需比较 interleave/本地策略而非一律绑定。

单独测每个改变，保留分配的核心数/配额相同，避免以额外 CPU 换取假收益；与[tokenization 池](../02-api-output/tokenization-pool.md)和异步回收线程共同限额。不要为了该候选修改整个服务器 IRQ/其他租户配置。

## 验证与退出

观测线程运行队列、context switch/迁移、CPU throttling、内存节点分布和 prepare/submit 的尾部，最终比较 TTFT/ITL/goodput。覆盖启动、fork/worker 重建、弹性 cpuset 变化和并发升高，确认网络/回收没有饥饿。若无收益、容量下降或绑核失效，恢复原 affinity/内存策略，并记录实际限制。

## 精确来源与缺口

[Linux cgroup v2 cpuset/CPU 文档](https://docs.kernel.org/admin-guide/cgroup-v2.html) 支撑资源限制；[sched_setaffinity](https://man7.org/linux/man-pages/man2/sched_setaffinity.2.html) 与 [set_mempolicy](https://man7.org/linux/man-pages/man2/set_mempolicy.2.html) 支撑线程亲和和新页策略，读取日期 2026-11-05。它们不证明某 Ascend 机器的最佳布局，拓扑与收益需实测。
