# T23-PAO_PROJECTION 测试矩阵

- 状态：已完成（R2）
- 设计：[T23-PAO_PROJECTION 设计](../architecture/T23_PAO_PROJECTION.md)

| 验收项 | 内容 | 证据 | 状态 |
| --- | --- | --- | --- |
| PAO-A1 | 词表 | `test_pao_names_and_enums_are_registered`、PAO 输入/CLI/菜单测试 | Passed |
| PAO-A2 | SCF→PAO | `test_pao_target_from_scf_defaults`、`test_pao_target_options_and_u_v`、`test_pao_rejects_wrong_tasks_and_kpoints_override` | Passed |
| PAO-A3 | NSCF→PAO | `test_nscf_attach_pao`、`test_cli_pao_target_and_nscf_attach` | Passed |
| PAO-A4 | U/V | `test_pao_target_options_and_u_v`、`test_pao_dependencies_and_ranges`、`test_pao_restart_load_sets_eacbn0_iteration_limit`、`test_pao_pairs_path_is_rebased_and_checked` | Passed |
| PAO-A5 | 来源/输出约束 | `test_pao_rejects_non_scf_source`、`test_pao_rejects_disk_io_none_and_disabled_source_outputs` | Passed |
| PAO-A6 | 菜单 | `test_menu_pao_model_forms`、`test_menu_pao_properties_form`、`test_menu_pao_model_preflight_warnings` | Passed |
| PAO-A7 | 质量门 | 全量 pytest、ruff check、ruff format --check | Passed |
| PAO-A8 | 投影/U/V 常用默认值 | `test_pao_projection_adds_common_defaults`、`test_pao_uv_generates_u_v_stage`、`test_cli_pao_target_and_nscf_attach` | Passed |

## 执行证据

- `tests/test_pao_input.py`：`11 passed`。
- `tests/test_cli.py`：`86 passed`。
- `tests/test_vocabulary.py`：`47 passed`。
- 全量测试：`984 passed`。
- `ruff check .`：`All checks passed!`。
- `ruff format --check .`：`182 files already formatted`。
