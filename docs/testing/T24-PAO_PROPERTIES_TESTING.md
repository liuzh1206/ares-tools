# T24-PAO_PROPERTIES 测试矩阵

- 设计：[T24-PAO_PROPERTIES](../architecture/T24_PAO_PROPERTIES.md)
- 状态：已完成（R2）

| 验收 | 内容 | 证据 | 状态 |
| --- | --- | --- | --- |
| PAOP-A1 | 词表 | `test_table_coverage`、`test_pao_names_and_enums_are_registered` | Passed |
| PAOP-A2 | PAO projection | `test_pao_projection_generates_from_scf`、`test_pao_projection_rejects_uv_and_property_fields` | Passed |
| PAOP-A3 | PAO U/V solve | `test_pao_uv_generates_u_v_stage`、`test_pao_uv_requires_u_v_fields`、`test_pao_uv_rejects_property_tasks` | Passed |
| PAOP-A4 | PAO properties | `test_pao_properties_reads_projection_input`、`test_pao_properties_need_a_property_task`、`test_pao_properties_require_projection_input` | Passed |
| PAOP-A5 | 直接参数与路径 | `test_pao_properties_accept_core_direct_flags`、`test_pao_properties_rebase_direct_paths` | Passed |
| PAOP-A6 | 目标程序 | `test_pao_properties_do_not_accept_program_target` | Passed |
| PAOP-A7 | 菜单 | `test_menu_pao_model_forms`、`test_menu_pao_properties_form`（含编号和范围输入）、`test_menu_pao_property_failure_keeps_form_settings`、`test_menu_pao_properties_rejects_scf_source`、`test_menu_inspect_builds_cli_argv` | Passed |
| PAOP-A8 | 基础默认参数 | `test_pao_properties_include_selected_task_defaults`、`test_menu_pao_property_parameters_cover_cli_options` | Passed |
| PAOP-A9 | 功能参数菜单 | `test_menu_pao_property_function_parameters`、`test_menu_pao_properties_form` | Passed |
| PAOP-A10 | 质量门 | 全量 pytest、ruff check、ruff format --check | Passed |

## 执行证据

- `tests/test_pao_properties.py`：`13 passed`。
- `tests/test_pao_input.py`：`11 passed`。
- `tests/test_cli.py`：`75 passed`。
- `tests/test_vocabulary.py`：`47 passed`。
- 全量测试：`761 passed`。
- `ruff check .`：`All checks passed!`。
- `ruff format --check .`：`175 files already formatted`。
