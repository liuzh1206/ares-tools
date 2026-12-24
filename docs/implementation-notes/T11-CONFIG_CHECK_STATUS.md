# T11-CONFIG_CHECK 状态

- 任务：`T11-CONFIG_CHECK`
- 分支：`main`（按用户要求直接在主分支完成）
- 基线：`4c1159a`
- 当前阶段：已完成（R2）
- 第一个未完成阶段：无
- 设计：[T11-CONFIG_CHECK 设计](../architecture/T11_CONFIG_CHECK.md)
- 测试矩阵：[T11-CONFIG_CHECK 测试](../testing/T11-CONFIG_CHECK_TESTING.md)
- 开放问题：[T11-CONFIG_CHECK 开放问题](../open-questions/T11-CONFIG_CHECK_OPEN_QUESTIONS.md)

## 阶段表

| 阶段 | 内容 | 前置 | 退出条件 | 状态 |
| --- | --- | --- | --- | --- |
| R0 | 设计、检查规则、JSON/退出码契约和测试计划 | `main` 基线 | 设计冻结 | 已完成 |
| R1 | `check_config`、CLI、文本/JSON 输出和测试 | R0 | 目标测试通过，任务文档同步 | 已完成 |
| R2 | 契约文档同步、完整检查、验收记录 | R1 | 全部验收行有证据，工作树干净 | 已完成 |

## 依赖

- `T02-VOCABULARY`：名称、作用域、枚举、布尔、`input_dft` 读取规则和 unknown 字段报告。
- 不依赖 T03/T04/T05/T06/T08/T09/T10 的运行时能力，也不依赖 ARES。

## 当前范围与实际缺口

- `config check`、文本/JSON 输出、检查规则和测试已实现。
- 不实现完整 ARES 科学校验、结构/赝势读取或 ARES 调用。

## 实现结果（R1）

- `check_config` 使用现有词表回读，报告 unknown 字段警告，并检查必需物种、k 点模式、
  DFTU、数值类型/范围、自旋一致性、meta-GGA 后端和固定势任务策略。
- 新增 `ConfigIssue`/`ConfigCheckReport` 和 `CONFIG_CHECK_SCHEMA = 1`，JSON 顶层及 issue
  字段固定。
- `config check [FILE] [--json]` 支持默认 `ares.toml`、文本/JSON 输出、退出码 0/3/5，
  只读不修改文件。
- 不调用 ARES，不读取结构或赝势。
- T11 目标测试：`64 passed`；全量：`700 passed`。
- R0 提交：`6be36b7 docs(config): record T11 config check design`。
- R1 提交：`22ddc0c feat(config): check ARES configurations locally`。

## 下一步

任务已关闭；下一任务为 `T12-CONFIG_APPLY`。
