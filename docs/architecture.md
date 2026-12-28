# 架构与维护说明

本文面向维护 `serving-blueprint` 的开发者与 Agent，说明仓库边界、当前强制机制与维护约定。执行任务的 Agent 请先读 [AGENTS.md](../AGENTS.md)。

## 1. 仓库边界

| 仓库 | 职责边界 |
| --- | --- |
| `serving-blueprint`（本仓） | 跨仓 Serving 级验收契约、可组合验证器与参考资料；不绑定具体业务仓内部目录、私有类实现或特定机器路径 |
| `infra-playground` | 版本固化、沙箱隔离、作业编排与榜单记录 |
| `pypto-serving` / `pypto-lib` | 代码事实、共享底座、模型与算子实现、仓内机制文档与强耦合 Repo-local Skill |
| `hw-native-sys/pypto-skills` | 通用协作、环境安装、基准评测与底层 Profiling 原子工具 Skill（插件分发） |

## 2. 当前实现状态

- **多目标验收与默认灵活打包**：`validation/targets.py` 与 `validation/release_gate.py` 支持三类目标——`standalone_artifact`（默认 `flexible` 任意目录摘要，仍禁止 symlink、缓存与外部参考引擎；兼容 `strict_12_file`）、`pypto_serving_integrated`（按 `source_revisions` 与 `model_family` 绑定身份）与 `graduation_compare`（认证基线包 + 集成目标对比精度与全性能矩阵，作为可选模式承载于 `scenarios/model-integration/` 下）；`validation/delivery/validate_delivery.py` 复用同一套核心检查原语兼容旧版 12 文件交付。
- **黑盒优先**：`schema: 2` 默认不强跑单进程扁平 `--help` CLI 参数检查（可按需显式开启 `target.check_cli_flags: true`），避免阻塞多角色部署（如 1P1D / Router）。
- **引导参考与工具 Skill 归属**：`methodology/` 承载浓缩后的可选引导参考（硬件不变量、Profiling/症状路由、Kernel 调优手册、Serving 模式与清单），并非硬性验收契约或前沿模型默认预加载内容；通用原子工具 Skill 由 `hw-native-sys/pypto-skills` 插件分发，本仓 `skills/opt-pypto-serving/` 暂作过渡副本保留，待插件完全替代后移除。

## 3. 强制机制（本仓已有 vs 外层职责）

- **本仓当前已落地**：
  - `scripts/evidence.py` 与 `validation/` 提供外部确定性校验（SHA-256 身份复算、完整 split 精度、关闭插桩的 clean A/B 性能比对）；
  - `.github/workflows/ci.yml`（PR / push `main`，`ubuntu-latest` 纯 CPU）运行 `compileall` 与 `tests/`（验证器单测、Spec 检查、零重复脚本、Markdown 相对链接、`playground-module.json` 格式）。
- **依赖外层运行环境（本仓不内置）**：
  - 只读挂载 / `chmod a-w` 等文件系统权限隔离须由外层运行环境（如 `infra-playground` 或容器沙箱）提供。

## 4. 仓内维护规则

- `scripts/` 是全仓唯一共享 Python 工具库，禁止在子目录复制同名脚本（CI 拦截）。
- 全仓 Markdown 相对链接必须真实存在（CI 拦截）。
- 知识与诊断条目沿用现有 frontmatter 字段（如 `reviewed_on`、`evidence_level`），不把单次历史结论写成全局默认；与目标仓主干代码冲突时以主干为准。
