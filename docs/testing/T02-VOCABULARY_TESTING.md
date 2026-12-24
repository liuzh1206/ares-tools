# T02-VOCABULARY 测试矩阵

- 当前阶段：R0（测试尚未执行）
- 设计：[T02-VOCABULARY 设计](../architecture/T02_VOCABULARY.md)
- 状态：[T02-VOCABULARY 状态](../implementation-notes/T02-VOCABULARY_STATUS.md)

## 验收矩阵

| 验收项 | 内容 | 期望 | 证据 | 状态 |
| --- | --- | --- | --- | --- |
| T02-A1 | 词表覆盖 | 29 个作用域、254 组大写/规范小写名称、53 个枚举键、189 个编号对和全部布尔键 | R1 覆盖测试 | Pending |
| T02-A2 | 大写与规范小写名称 | `[CTRL]` 与 `[control]`、`CALC` 与 `calculation` 等解析到同一内部规范模型 | R1 参数化测试 | Pending |
| T02-A3 | 生成形式 | `emit_document` 一律输出大写名称、数字枚举和 `true`/`false` | R1 往返测试 | Pending |
| T02-A4 | 冲突/作用域 | 同表大小写同时出现、错误大小写、已知字段放错作用域时报 `InputError` | R1 测试 | Pending |
| T02-A5 | 枚举值 | 只接受数字；枚举文字写法、越界编号、非整数报错并列出合法 `编号=名称` | R1 测试 | Pending |
| T02-A6 | 布尔值 | 解析接受 `true`/`false` 和 `1`/`0`，生成一律 `true`/`false` | R1 测试 | Pending |
| T02-A7 | `input_dft`/后端 | builtin 1/2、libxc 402/406/428 与数字对、名称、后端冲突、编号空间错误 | R1 测试 | Pending |
| T02-A8 | `xc_backend`/`libxc` | 枚举/布尔解析、同时出现时一致/冲突、输出 `XCBACK` 数字 | R1 测试 | Pending |
| T02-A9 | `VDW` | 数字 0–2 路由 `vdw_corr`，3–9 路由 `vdw_correction`；`VDWCORR` 保持规范键 | R1 测试 | Pending |
| T02-A10 | 数组枚举 | 数组逐元素转换、校验和输出 | R1 测试 | Pending |
| T02-A11 | 未知字段 | 保留原名称和值；`unknown_fields` 能列出路径 | R1 测试 | Pending |
| T02-A12 | 输入安全 | 不修改调用方输入对象；路径、标签、前缀等字符串保持不变 | R1 测试 | Pending |
| T02-A13 | 依赖边界 | 词表不依赖 ARES、`seekpath` 或 `spglib` | 导入检查 | Pending |
| T02-A14 | 质量门 | 完整 `pytest`、`ruff check`、`ruff format --check` 通过 | R2 执行记录 | Pending |

## 执行证据

待 R1/R2 执行后补充命令、实际输出和 PASS/FAIL 结论。R0 阶段不将任何验收项标记为通过。
