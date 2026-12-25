# T02-VOCABULARY 测试矩阵

- 当前阶段：已完成（R2）
- 设计：[T02-VOCABULARY 设计](../architecture/T02_VOCABULARY.md)
- 状态：[T02-VOCABULARY 状态](../implementation-notes/T02-VOCABULARY_STATUS.md)

## 验收矩阵

| 验收项 | 内容 | 期望 | 证据 | 状态 |
| --- | --- | --- | --- | --- |
| T02-A1 | 词表覆盖 | 29 个作用域、254 组大写/规范小写名称、53 个枚举键、189 个编号对、34 个布尔路径和 3 个数组枚举键 | `test_table_coverage`；一次性对照 ARES 输入规范核对名称与枚举表 | Passed |
| T02-A2 | 大写与规范小写名称 | `[CTRL]` 与 `[control]`、`CALC` 与 `calculation` 等解析到同一内部规范模型 | `test_all_names_resolve_from_both_spellings`、`test_normalize_accepts_both_name_spellings_and_emit_uses_uppercase` | Passed |
| T02-A3 | 生成形式 | `emit_document` 一律输出大写名称、数字枚举和 `true`/`false` | `test_normalize_accepts_both_name_spellings_and_emit_uses_uppercase` | Passed |
| T02-A4 | 冲突/作用域 | 同表大小写同时出现、错误大小写、已知字段放错作用域和已知历史拼写报 `InputError` | `test_conflicting_spellings_are_rejected`、`test_wrong_case_wrong_scope_and_historical_spellings_are_rejected` | Passed |
| T02-A5 | 枚举值 | 接受 ARES 枚举词或数字；未知词、越界编号、非整数报错并列出合法 `编号=名称` | `test_normalize_accepts_enum_words_and_emit_uses_numeric_codes`、`test_enum_validation_errors`、`test_all_enum_codes_roundtrip` | Passed |
| T02-A6 | 布尔值 | 解析接受 `true`/`false` 和 `1`/`0`，生成一律 `true`/`false` | `test_boolean_values_accept_toml_booleans_and_integers` | Passed |
| T02-A7 | `input_dft`/后端 | builtin 1/2、libxc 402/406/428 与数字对、名称、后端冲突、编号空间错误 | `test_input_dft_spaces_and_emit`、`test_input_dft_errors` | Passed |
| T02-A8 | `xc_backend`/`libxc` | 枚举/布尔解析、同时出现时一致/冲突、输出 `XCBACK` 数字 | `test_xc_backend_aliases_and_conflicts` | Passed |
| T02-A9 | `VDW` | 数字 0–2 路由 `vdw_corr`，3–9 路由 `vdw_correction`；配方名称与 `VDWCORR` 保持特殊值 | `test_vdw_value_dependent_name`、`test_vdwcorr_keeps_special_recipe_values` | Passed |
| T02-A10 | 数组枚举 | 数组逐元素接受枚举词或数字、校验并按数字输出 | `test_normalize_accepts_enum_words_and_emit_uses_numeric_codes`、`test_enum_validation_errors` | Passed |
| T02-A11 | 未知字段 | 保留原名称和值；`unknown_fields` 能列出路径 | `test_arrays_of_tables_and_unknown_fields`、`test_unknown_fields_accepts_raw_and_normalized_documents` | Passed |
| T02-A12 | 输入安全 | 不修改调用方输入对象；路径、标签、前缀等字符串保持不变 | 往返测试中的输入深拷贝断言；字符串字段样例 | Passed |
| T02-A13 | 依赖边界 | 词表不依赖 ARES、`ase`、`spglib`、`scipy` 或 `matplotlib` | `test_vocabulary_import_does_not_load_heavy_dependencies` | Passed |
| T02-A14 | 质量门 | 完整 `pytest`、`ruff check`、`ruff format --check` 通过 | 下方执行证据 | Passed |

## 执行证据

- T02 目标测试：`tests/test_vocabulary.py` 为 `46 passed`；全量：`713 passed`。
- `ruff check .`：`All checks passed!`。
- `ruff format --check .`：`149 files already formatted`。
- 一次性对照 ARES 输入规范核对 `NAME_TABLE` 与 `ENUM_TABLES`：`names match: True`，
  `enums match: True`。
- `git diff --check`：通过。
- 历史拼写用例覆盖 `SMEARW`、`KPATH`、`B_field`；`WIDTH` 在 `system.dipole` 中仍作为当前
  名称正常解析。
