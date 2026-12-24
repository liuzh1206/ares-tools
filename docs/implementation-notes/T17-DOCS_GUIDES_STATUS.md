# T17-DOCS_GUIDES 状态

- 任务：`T17-DOCS_GUIDES`
- 分支：`main`（按用户要求直接在主分支完成）
- 基线：`f47511b`
- 当前阶段：已完成（R2）
- 第一个未完成阶段：无
- 设计：[T17-DOCS_GUIDES 设计](../architecture/T17_DOCS_GUIDES.md)
- 测试矩阵：[T17-DOCS_GUIDES 测试](../testing/T17-DOCS_GUIDES_TESTING.md)
- 开放问题：[T17-DOCS_GUIDES 开放问题](../open-questions/T17-DOCS_GUIDES_OPEN_QUESTIONS.md)

## 阶段表

| 阶段 | 内容 | 前置 | 退出条件 | 状态 |
| --- | --- | --- | --- | --- |
| R0 | 用户指南/兼容文档范围、索引和测试计划 | `main` 基线 | 设计冻结 | 已完成 |
| R1 | `USAGE.md`、`RELEASE_AND_COMPATIBILITY.md`、README/索引更新 | R0 | 链接和内容审查通过 | 已完成 |
| R2 | 文档一致性、链接检查和验收记录 | R1 | 全部验收行有证据，工作树干净 | 已完成 |

## 依赖

- T01–T16 的已完成行为和契约。
- `docs/guides/ARES_CELL.md`、现有用户 README 和任务测试记录。
- T18 负责发布自动化，本任务不写发布脚本或上传。

## 当前范围与缺口

- 已增加使用指南和发布/兼容说明，并在 README、文档索引中建立入口。
- 未执行版本提升、发布或 `1.0.0` 决策；这些由 T18/T19 处理。

## 实现结果（R1）

- 新增 `docs/guides/USAGE.md`：安装、五类 CLI 工作流、k 点模式示例、输入/输出约定和范围
  限制。
- 新增 `docs/guides/RELEASE_AND_COMPATIBILITY.md`：版本状态、Python/依赖、ARES 格式兼容
  表、变更/弃用规则和发布检查。
- 根 README 和 `docs/README.md` 增加入口；根 README 状态改为 M4 硬化/CI/发布阶段。
- 未改生产代码、版本号或发布状态；文档链接检查通过。
- R0 提交：`a4e6543 docs(guides): record T17 documentation design`。
- R1 提交：`ffaaece docs(guides): add usage and compatibility guides`。

## 下一步

任务已关闭；下一任务为 `T18-RELEASE_AUTOMATION`。
