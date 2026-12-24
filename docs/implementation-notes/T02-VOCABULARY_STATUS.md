# T02-VOCABULARY 状态

- 任务：`T02-VOCABULARY`
- 分支：`feat/t02-vocabulary`
- 基线：`main` @ `2e8298d`
- 当前阶段：R0（设计待确认）
- 第一个未完成阶段：R0
- 设计：[T02-VOCABULARY 设计](../architecture/T02_VOCABULARY.md)
- 测试矩阵：[T02-VOCABULARY 测试](../testing/T02-VOCABULARY_TESTING.md)
- 开放问题：[T02-VOCABULARY 开放问题](../open-questions/T02-VOCABULARY_OPEN_QUESTIONS.md)

## 阶段表

| 阶段 | 内容 | 前置 | 退出条件 | 状态 |
| --- | --- | --- | --- | --- |
| R0 | 设计、覆盖范围确认、三件套记录 | `main` 基线 | 开放问题确认，设计与现有架构一致 | 进行中 |
| R1 | 数据表、名称/枚举/布尔转换、特殊选择器、测试 | R0 | 目标测试通过，任务文档同步 | 未开始 |
| R2 | 契约文档同步、完整检查、与后续模块接口验证 | R1 | 全部验收行有证据，工作树干净 | 未开始 |

## 依赖

- 无前置任务。
- 后续消费方：`T04-INSPECT`、`T09-CONFIG_INIT`、`T10-CONFIG_DERIVE`、`T11-CONFIG_CHECK`、
  `T12-CONFIG_APPLY`、`T13-KPOINTS_GENERATE`。

## 已完成

- 按最新项目约定整理 T02 设计初稿：
  - 大写是 ARES 官方推荐写法，规范小写名称也支持解析；
  - 枚举键的值只接受数字，内部使用规范枚举值；
  - 生成一律输出大写名称、数字枚举和 `true`/`false`；
  - 覆盖 `input_dft`、`xc_backend`/`libxc`、`VDW` 等特殊情况；
  - 词表数据独立维护，不复制 ARES 源码。

## 待确认

- [T02-OQ-01](../open-questions/T02-VOCABULARY_OPEN_QUESTIONS.md)：历史非规范写法的处理。
- [T02-OQ-02](../open-questions/T02-VOCABULARY_OPEN_QUESTIONS.md)：未知字段的保留和报告方式。

## 下一步

等待开放问题确认；确认后从 R1 开始实现数据表、名称/枚举/布尔转换和测试。
