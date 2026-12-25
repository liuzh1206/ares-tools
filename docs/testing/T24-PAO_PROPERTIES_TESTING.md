# T24-PAO_PROPERTIES 测试矩阵

- 设计：[T24-PAO_PROPERTIES](../architecture/T24_PAO_PROPERTIES.md)
- 状态：已完成（R2）

| 验收 | 内容 | 证据 | 状态 |
| --- | --- | --- | --- |
| PAOP-A1 | 词表 | `test_table_coverage`、`test_pao_names_and_enums_are_registered` | Passed |
| PAOP-A2 | `pao run` | `test_pao_run_merges_properties_and_keeps_model_fields`、`test_pao_run_requires_interp_for_properties`、`test_pao_run_needs_a_property_task`、`test_pao_properties_require_pao_model_source` | Passed |
| PAOP-A3 | `pao files` | `test_pao_files_requires_postprocessing_and_strips_projection_keys`、`test_pao_files_rejects_fragment_assembly_fields`、`test_pao_files_needs_a_property_task`、`test_pao_fragment_mode_must_match_subcommand`、`test_pao_files_accepts_direct_property_flag_without_fragment` | Passed |
| PAOP-A4 | 入口隔离与路径 | `test_pao_target_accepts_current_property_fragment`、`test_cli_pao_target_accepts_property_fragment`、`test_pao_fragment_paths_are_rebased_to_output_directory` | Passed |
| PAOP-A5 | 菜单 | `test_menu_pao_property_form`、`test_menu_pao_property_failure_keeps_form_settings` | Passed |
| PAOP-A6 | 质量门 | 全量 pytest、ruff check、ruff format --check | Passed |

## 执行证据

- `tests/test_pao_properties.py`：`11 passed`。
- `tests/test_pao_input.py`：`13 passed`。
- `tests/test_cli.py`：`60 passed`。
- `tests/test_vocabulary.py`：`46 passed`。
- 全量测试：`747 passed`。
- `ruff check .`：`All checks passed!`。
- `ruff format --check .`：`171 files already formatted`。
