# Serving Blueprint

面向 PyPTO/昇腾推理服务的验收契约、验证器与参考资料仓库。支持灵活目录独立包、`pypto-serving` 集成目标、毕业对比及兼容旧版 12 文件白名单。

## 协作边界

```mermaid
flowchart TB
    SB["serving-blueprint\n验收契约 / 验证器 / 参考资料"]
    IP["infra-playground\n版本固化 / 沙箱隔离 / 作业编排 / 榜单"]
    PS["pypto-serving + pypto-lib\n共享服务底座 / 集成模型 / 算子与观测控制原语"]
    MR["模型专仓\n单模型定制引擎 / 融合实验 / 独立部署"]

    IP -->|"按 commit 装配"| SB
    IP -->|"按 commit 检出与隔离"| PS
    IP -->|"按 commit 检出与隔离"| MR

    SB -->|"黑盒契约与目标适配验收"| MR
    SB -->|"黑盒契约与目标适配验收"| PS
```

## 快速入口

- Agent 操作说明：[AGENTS.md](AGENTS.md)
- 架构边界与维护：[docs/architecture.md](docs/architecture.md)
- 验证器目录索引：[validation/README.md](validation/README.md)
- 场景索引：[docs/scenario-index.md](docs/scenario-index.md)

## 接入 `infra-playground` 与本地自检

根目录提供 [playground-module.json](playground-module.json)（`schema: 1`、`kind: "tool"`），供 `infra-playground` 按固定 commit 检出引用。

本地运行自检（纯 CPU，需先安装 `pyyaml`）：

```bash
python3 -m pip install pyyaml
python3 -m compileall -q scripts validation tests
python3 -m unittest discover -s tests -v
```

运行任务前，将对应 `scenarios/<scenario>/input_spec.yaml` 复制到仓库外填写，并通过 `TASK_INPUT` 传入（权重、运行环境与原始证据均保存在仓库外部）：

```bash
cp -i scenarios/model-incubation/input_spec.yaml ../task-input.yaml
export TASK_INPUT="$PWD/../task-input.yaml"
```

## 当前目录

- `AGENTS.md` / `playground-module.json`：Agent 操作说明与 `infra-playground` 模块描述符。
- `docs/`：架构与维护说明、场景索引。
- `scenarios/`：3 个核心正交场景（`model-incubation`、`model-integration`、`serving-optimization`）的 `input_spec.yaml`、目标与工作流，及历史入口与栈升级回归归口说明。
- `contracts/`：跨目标共享 Serving 黑盒验证契约（`serving_contract.yaml`）。
- `validation/`：Serving 行为、精度、性能、Profile、预检、目标适配、统一终审门禁、旧版 12 文件交付验证与 `negative_boundaries.jsonl` 读写工具。
- `scripts/`：全仓唯一共享 Python 工具库（证据检查、结果比较与 trace 工具）。
- `methodology/`：按需加载的可选引导参考（Ascend/PyPTO/Simpler 硬件不变量、Profiling 与症状路由、Kernel 调优手册、Serving 模式与清单；非硬契约、非默认预加载）。入口见 [methodology/SKILL.md](methodology/SKILL.md)。
- `skills/opt-pypto-serving/`：过渡期本地 Skill（待 `hw-native-sys/pypto-skills` 插件替代后移除）。
- `tests/`：CI 必跑的 `unittest` 套件（验证器、Spec 与仓库卫生检查）。
