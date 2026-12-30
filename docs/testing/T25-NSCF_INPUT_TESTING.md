# T25-NSCF_INPUT 测试矩阵

- 设计：[T25-NSCF_INPUT](../architecture/T25_NSCF_INPUT.md)
- 状态：已完成（R1）

| 验收 | 内容 | 证据 | 状态 |
| --- | --- | --- | --- |
| NSCF-A1 | 独立 CLI | `test_nscf_generates_from_scf`、`test_nscf_default_output_uses_task_name` | Passed |
| NSCF-A2 | 固定势契约 | `test_nscf_bands_requires_kpoints`、`test_nscf_rejects_non_scf_source`、`test_nscf_dos_uses_source_kpoints` | Passed |
| NSCF-A2b | 直接 k 点与片段补充 | `test_nscf_direct_line_kpoints`、`test_nscf_auto_path_uses_source_structure`、`test_nscf_direct_options_require_kpoint_mode`、`test_nscf_generates_from_scf` | Passed |
| NSCF-A3 | optics | `test_nscf_optics_direct_parameters`、`test_nscf_optics_fragment_and_no_saveeig`、`test_nscf_optics_file_on_non_optics_task`；目标写 `[OPT]` 默认和 `[OUT]` 基础 | Passed |
| NSCF-A4 | 输出安全 | `test_nscf_output_requires_force` | Passed |
| NSCF-A5 | PAO 附加 | `test_cli_pao_target_and_nscf_attach`（`tests/test_pao_input.py`） | Passed |
| NSCF-A6 | 菜单入口与顺序 | `test_menu_nscf_default`、`test_menu_nscf_attach_pao`、`test_menu_nscf_optics_direct`、`test_menu_nscf_missing_kpoint_notice`、`test_menu_nscf_failure_keeps_form_settings` | Passed |
| NSCF-A7 | 移除了 config derive | `tests/test_config_derive.py` 内部语义测试；CLI `config derive` 测试删除；菜单不再有 Create new input | Passed |
| NSCF-A8 | 确认与 warning 预检 | `test_menu_nscf_preflight_warnings_force_continue`、`test_menu_nscf_preflight_warning_defaults_to_no`、`test_menu_no_warnings_defaults_to_yes` | Passed |
| NSCF-A9 | 质量门 | 全量 pytest、ruff check、ruff format --check | Passed |
| NSCF-A10 | Source SCF 自动填充与颜色 | `test_menu_nscf_autofills_source_kpoints_and_nbnd`、`test_menu_nscf_auto_values_stay_neutral_until_manual`；生成输入大写保留源态、补 `[SYS]`/`[ELEC]`/`[SYMMET]`/任务 `[OUT]` 由 `test_nscf_generates_from_scf` 验证 | Passed |
| NSCF-A11 | bands 的 SCF k 点警告 | `test_menu_bands_kpoints_warns_after_scf_source`、`test_menu_bands_warns_for_auto_source_line_kpoints` | Passed |

## 执行证据

- `tests/test_nscf_input.py`：`15 passed`。
- `tests/test_cli.py`：`90 passed`。
- `tests/test_pao_input.py`：`12 passed`。
- `tests/test_pao_properties.py`：`57 passed`。
- `tests/test_config_derive.py`：`56 passed`。
- `tests/test_vocabulary.py`：`48 passed`。
- 全量测试：`1165 passed`。
