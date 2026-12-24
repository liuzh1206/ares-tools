# T10-CONFIG_DERIVE 状态

- 任务：`T10-CONFIG_DERIVE`
- 分支：`main`（按用户要求直接在主分支完成）
- 基线：`b04f050`
- 当前阶段：R1（待开始）
- 第一个未完成阶段：R1
- 设计：[T10-CONFIG_DERIVE 设计](../architecture/T10_CONFIG_DERIVE.md)
- 测试矩阵：[T10-CONFIG_DERIVE 测试](../testing/T10-CONFIG_DERIVE_TESTING.md)
- 开放问题：[T10-CONFIG_DERIVE 开放问题](../open-questions/T10-CONFIG_DERIVE_OPEN_QUESTIONS.md)

## 阶段表

| 阶段 | 内容 | 前置 | 退出条件 | 状态 |
| --- | --- | --- | --- | --- |
| R0 | 设计、源/目标任务规则、覆盖/片段/输出契约和测试计划 | `main` 基线 | 设计冻结 | 已完成 |
| R1 | `config derive`、覆盖/片段/警告/输出和测试 | R0 | 目标测试通过，任务文档同步 | 待开始 |
| R2 | 契约文档同步、完整检查、验收记录 | R1 | 全部验收行有证据，工作树干净 | 待开始 |

## 依赖

- `T02-VOCABULARY`：源回读、名称/枚举规范化和大写输出。
- `T09-CONFIG_INIT`：配置模型、路径和写出模式。
- `T03-STRUCTURES`：结构覆盖时重新校验物种映射。

## 当前范围与实际缺口

- `config derive`、任务分类、自包含覆盖、固定势约束、k 点/光学片段、警告和输出安全尚未实现。
- 不实现 Wannier/PAO 目标、完整科学校验或自动空带数推断。

## 下一步

R1：实现派生核心、CLI、覆盖校验、片段规范化、警告和测试，并尽可能用 ARES 输入解析检查验证。
