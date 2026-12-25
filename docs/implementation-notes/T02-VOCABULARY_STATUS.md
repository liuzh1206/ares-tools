# T02-VOCABULARY 状态

- 任务：`T02-VOCABULARY`
- 分支：`main`（按用户要求直接在主分支完成；`feat/t02-vocabulary` 已删除）
- 基线：`main` @ `b72ca59`（R0 文档归档）
- 当前阶段：已完成（R2）
- 第一个未完成阶段：无
- 设计：[T02-VOCABULARY 设计](../architecture/T02_VOCABULARY.md)
- 测试矩阵：[T02-VOCABULARY 测试](../testing/T02-VOCABULARY_TESTING.md)
- 开放问题：[T02-VOCABULARY 开放问题](../open-questions/T02-VOCABULARY_OPEN_QUESTIONS.md)

## 阶段表

| 阶段 | 内容 | 前置 | 退出条件 | 状态 |
| --- | --- | --- | --- | --- |
| R0 | 设计、覆盖范围确认、三件套记录 | `main` 基线 | 开放问题确认，设计与现有架构一致 | 已完成 |
| R1 | 数据表、名称/枚举/布尔转换、特殊选择器、测试 | R0 | 目标测试通过，任务文档同步 | 已完成 |
| R2 | 契约文档同步、完整检查、与后续模块接口验证 | R1 | 全部验收行有证据，工作树干净 | 已完成 |

## 依赖

- 无前置任务。
- 后续消费方：`T04-INSPECT`、`T09-CONFIG_INIT`、`T10-CONFIG_DERIVE`、`T11-CONFIG_CHECK`、
  `T12-CONFIG_APPLY`、`T13-KPOINTS_GENERATE`。

## 实现结果

- 冻结 29 个作用域、254 组大写/规范小写名称、53 个枚举键、189 个编号对、34 个布尔路径和
  3 个数组枚举键；一次性对照 ARES 输入规范核对名称表与枚举表，结果均一致。
- 实现 `normalize_document`、`emit_document`、`canonical_name`、`uppercase_name`、
  `enum_code`、`enum_word`、`unknown_fields` 和只读数据常量。
- 解析接受大写官方名称与规范小写名称、ARES 枚举词或数字、`true`/`false`/`1`/`0` 布尔值；
  生成一律大写名称、数字枚举和 `true`/`false`。
- 7 个已知历史拼写明确报输入错误；未知字段保留并由 `unknown_fields` 报告。
- 实现 `input_dft` 内置/libxc 编号空间、`xc_backend`/`libxc` 冲突检查、`VDW` 值相关分支、
  数组枚举和数组表作用域。
- R1 提交：`99e621b feat(vocabulary): implement ARES input vocabulary`。
- 测试：`tests/test_vocabulary.py` 全部通过；后续枚举词输入补强后 `46 passed`，全量
  `746 passed`；`ruff check` 和 `ruff format --check` 通过。
- 后续补强（2026-12-24）：按用户要求，词表解析改为接受 ARES 枚举词与数字，生成仍固定为大写
  名称和数字枚举；新增枚举词/数组枚举往返测试。
- 后续补强（2026-12-25）：按 ARES2026 `762b363c3` 补齐当前 125 个 `[PAO]` 字段别名、
  布尔路径和 7 个整数枚举表，支撑 T24 PAO 性质和独立 `ares-pao` 输入生成。

## 开放问题

- `T02-OQ-01` 已决：不兼容历史写法；已知历史拼写明确报错。
- `T02-OQ-02` 已决：未知字段保留，并通过 `unknown_fields` 报告。

## 下一步

任务已关闭，无需恢复；下一任务为 `T03-STRUCTURES`。
