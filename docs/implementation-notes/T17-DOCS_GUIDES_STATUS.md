# T17-DOCS_GUIDES 状态

- 任务：`T17-DOCS_GUIDES`
- 分支：`main`（按用户要求直接在主分支完成）
- 基线：`f47511b`
- 当前阶段：R0（进行中）
- 第一个未完成阶段：R1
- 设计：[T17-DOCS_GUIDES 设计](../architecture/T17_DOCS_GUIDES.md)
- 测试矩阵：[T17-DOCS_GUIDES 测试](../testing/T17-DOCS_GUIDES_TESTING.md)
- 开放问题：[T17-DOCS_GUIDES 开放问题](../open-questions/T17-DOCS_GUIDES_OPEN_QUESTIONS.md)

## 阶段表

| 阶段 | 内容 | 前置 | 退出条件 | 状态 |
| --- | --- | --- | --- | --- |
| R0 | 用户指南/兼容文档范围、索引和测试计划 | `main` 基线 | 设计冻结 | 进行中 |
| R1 | `USAGE.md`、`RELEASE_AND_COMPATIBILITY.md`、README/索引更新 | R0 | 链接和内容审查通过 | 待开始 |
| R2 | 文档一致性、链接检查和验收记录 | R1 | 全部验收行有证据，工作树干净 | 待开始 |

## 依赖

- T01–T16 的已完成行为和契约。
- `docs/guides/ARES_CELL.md`、现有用户 README 和任务测试记录。
- T18 负责发布自动化，本任务不写发布脚本或上传。

## 当前范围与缺口

- 尚无独立使用指南和发布/兼容说明；README 当前包含命令摘要但没有端到端示例。
- 发布版本仍为 `0.1.0`，`1.0.0` 决策由 T19 处理。

## 下一步

R0 冻结文档结构和覆盖范围；R1 编写并索引文档。
