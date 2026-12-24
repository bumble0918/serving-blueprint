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

- **独立服务包验收**：`scripts/evidence.py`（`PRODUCTION_FILES`）与 `validation/delivery/validate_delivery.py` 当前检查 12 文件独立包白名单，且禁止在 `requirements.txt` 中依赖 `pypto-serving`/`pypto-lib` 与参考推理引擎。
- **工具 Skill 归属**：通用原子工具 Skill 由 `hw-native-sys/pypto-skills` 插件分发；本仓 `skills/` 下仍保留部分本地 Skill 作为过渡副本。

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
