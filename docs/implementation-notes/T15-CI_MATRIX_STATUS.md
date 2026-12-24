# T15-CI_MATRIX 状态

- 任务：`T15-CI_MATRIX`
- 分支：`main`（按用户要求直接在主分支完成）
- 基线：`d659f02`
- 当前阶段：R0（进行中）
- 第一个未完成阶段：R1
- 设计：[T15-CI_MATRIX 设计](../architecture/T15_CI_MATRIX.md)
- 测试矩阵：[T15-CI_MATRIX 测试](../testing/T15-CI_MATRIX_TESTING.md)
- 开放问题：[T15-CI_MATRIX 开放问题](../open-questions/T15-CI_MATRIX_OPEN_QUESTIONS.md)

## 阶段表

| 阶段 | 内容 | 前置 | 退出条件 | 状态 |
| --- | --- | --- | --- | --- |
| R0 | OQ-07 决策、CI/矩阵设计和测试计划 | `main` 基线 | 设计冻结 | 进行中 |
| R1 | 版本元数据、CI 工作流、本地矩阵验证和文档同步 | R0 | 三版本矩阵通过，OQ-07 关闭 | 待开始 |
| R2 | 契约文档同步、完整检查、验收记录 | R1 | 全部验收行有证据，工作树干净 | 待开始 |

## 依赖

- M1–M3 功能已完成。
- `TASKS.md` 的 M4 任务顺序：T15 → T16 → T17 → T18 → T19。
- GitHub 仓库远端已配置；本任务只创建工作流，不 push。

## 当前范围与缺口

- OQ-07 仍开放；CI 工作流尚未创建。
- `requires-python` 与 Ruff 目标版本仍是 3.9。

## 下一步

R0 冻结 Python 3.11/3.12/3.13 矩阵和 CI 步骤；R1 实施并做本地矩阵验证。
