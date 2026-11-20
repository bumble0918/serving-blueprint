# 内容维护约定

Blueprint 中的内容按使用场景、问题诊断、优化机制、技术实现、操作流程和验证要求组织。仓库根目录 `SKILL.md` 是唯一 Agent 入口，新增方法应放在能表达其主要职责的目录中，再由根入口路由，避免在多个目录复制同一段正文。

## Skill 资源边界

Blueprint 作为 [Infra Playground](https://github.com/co-agent-serving/infra-playground.git) 的 Skill Module 安装时，整个仓库会进入 `.agents/skills/serving-blueprint/`。根 `SKILL.md` 负责路由，`references/` 保存跨领域方法目录，`scripts/` 保存可复用的证据处理工具。文档之间使用相对于 Blueprint 根目录的链接，工具使用外部传入的证据目录。

目录内不新增嵌套 `SKILL.md`，避免同一知识被安装为多个自动 Skill。需要独立触发条件时，先在根入口增加路由，再把详细方法放到 references 或现有领域目录。

## 条目关系

```text
scenario
  → diagnostics
  → domains
  → implementations
  → workflows
  → validation
  → feedback / experiments
```

关系用于帮助 Agent 路由内容，不表示所有关联条目都必须执行。

## 内容成熟度

条目应区分内容成熟度和证据强度：

- `outline`：只有范围和后续补充方向；
- `linked`：已经关联来源或其他条目；
- `complete`：规定的机制、适用性、实施和验证内容已写全；
- `retired`：不再作为当前入口，但保留迁移说明。

证据可以是设计假设、源码审阅、外部报告、设备结果或独立复现。内容完整不等于设备验证通过。

## 优化卡最小内容

优化卡至少说明：

- 适用场景和前置条件；
- 需要观察的事实；
- 机制和候选动作；
- 反例、代价和风险；
- 正确性和性能验证；
- 采用、拒绝或回滚条件；
- 来源和证据范围。

优化卡描述候选空间和验证方法，不把某种机制设为所有模型的默认配置。

## 来源和案例

来源用于支撑具体结论，应说明版本、文件或章节和支持范围。实验案例用于保存事实、结果和限制，不自动提升关联优化卡的证据等级。

一次尝试先记录在 `feedback/`。经过审阅并确认具有跨任务复用价值后，再整理到 `experiments/` 或知识条目。失败、无收益和不适用的结果也可以成为有效案例。
