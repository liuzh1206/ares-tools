# T12-CONFIG_APPLY 状态

- 任务：`T12-CONFIG_APPLY`
- 分支：`main`（按用户要求直接在主分支完成）
- 基线：`ce16fca`
- 当前阶段：R1（待开始）
- 第一个未完成阶段：R1
- 设计：[T12-CONFIG_APPLY 设计](../architecture/T12_CONFIG_APPLY.md)
- 测试矩阵：[T12-CONFIG_APPLY 测试](../testing/T12-CONFIG_APPLY_TESTING.md)
- 开放问题：[T12-CONFIG_APPLY 开放问题](../open-questions/T12-CONFIG_APPLY_OPEN_QUESTIONS.md)

## 阶段表

| 阶段 | 内容 | 前置 | 退出条件 | 状态 |
| --- | --- | --- | --- | --- |
| R0 | 设计、片段/合并/备份/输出契约和测试计划 | `main` 基线 | 设计冻结 | 已完成（仅文档） |
| R1 | `apply_fragment`、备份、CLI、文本保真与测试 | R0 | 目标测试通过，任务文档同步 | 待开始 |
| R2 | 契约文档同步、完整检查、验收记录 | R1 | 全部验收行有证据，工作树干净 | 待开始 |

## 依赖

- `T02-VOCABULARY`：名称、标量/枚举/布尔和 section 身份规范化。
- `T11-CONFIG_CHECK`：共享本地校验边界；不把完整配置检查强加给片段。
- `core/fs.py`：备份和原子替换。
- 不依赖 ARES、结构读取或求解器。

## 当前范围与实际缺口

- R0 文档已记录；`config apply`、`apply_fragment`、备份、diff 和测试尚未实现，按用户要求
  先不实现。
- 后续实现只处理简单顶层 section；嵌套/数组/inline table、完整配置生成和全局默认配置
  不在本任务范围。

## 下一步

R1：在用户要求时实现片段解析、section 合并、备份/原子写、dry-run 和 CLI。
