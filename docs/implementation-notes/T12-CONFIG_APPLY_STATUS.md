# T12-CONFIG_APPLY 状态

- 任务：`T12-CONFIG_APPLY`
- 分支：`main`（按用户要求直接在主分支完成）
- 基线：`ce16fca`
- 当前阶段：已完成（R2）
- 第一个未完成阶段：无
- 设计：[T12-CONFIG_APPLY 设计](../architecture/T12_CONFIG_APPLY.md)
- 测试矩阵：[T12-CONFIG_APPLY 测试](../testing/T12-CONFIG_APPLY_TESTING.md)
- 开放问题：[T12-CONFIG_APPLY 开放问题](../open-questions/T12-CONFIG_APPLY_OPEN_QUESTIONS.md)

## 阶段表

| 阶段 | 内容 | 前置 | 退出条件 | 状态 |
| --- | --- | --- | --- | --- |
| R0 | 设计、片段/合并/备份/输出契约和测试计划 | `main` 基线 | 设计冻结 | 已完成（仅文档） |
| R1 | `apply_fragment`、备份、CLI、文本保真与测试 | R0 | 目标测试通过，任务文档同步 | 已完成 |
| R2 | 契约文档同步、完整检查、验收记录 | R1 | 全部验收行有证据，工作树干净 | 已完成 |

## 依赖

- `T02-VOCABULARY`：名称、标量/枚举/布尔和 section 身份规范化。
- `T11-CONFIG_CHECK`：共享本地校验边界；不把完整配置检查强加给片段。
- `core/fs.py`：备份和原子替换。
- 不依赖 ARES、结构读取或求解器。

## 当前范围与实际缺口

- `config apply`、`apply_fragment`、`.bak`/编号备份、unified diff、CLI 和测试已实现。
- 只处理简单顶层 section；嵌套/数组/inline table、完整配置生成和全局默认配置不在本任务
  范围。

## 实现结果（R1）

- `config.apply_fragment` 实现片段回读/转换、section 身份匹配、原文边界合并、text 保真、
  merged TOML 复验、dry-run 和 `ApplyResult`。
- `core.fs.backup_file` 实现 `.bak`/`.bak.N` 独占备份；有变化才备份，写入使用原子替换。
- `config apply` CLI 实现 `--target`/`--fragment`/`--replace`/`--dry-run`、成功/无变化/
  dry-run 输出和未知字段 warning；目标/片段必须显式给出。
- 嵌套 table、数组 table、inline table 和根标量片段被拒绝；目标复杂 section 和未知
  section 原样保留。
- T12 目标测试：`tests/test_config_apply.py`、`tests/test_config_apply_cli.py` 和
  `tests/test_fs.py` 共 `41 passed`；全量：`569 passed`。
- R0 提交：`c8068f5 docs(config): record T12 config apply design`。
- R1 提交：`7b35a67 feat(config): merge simple sections into ARES configurations`。

## 下一步

任务已关闭；下一任务为 `T13-KPOINTS_GENERATE`。
