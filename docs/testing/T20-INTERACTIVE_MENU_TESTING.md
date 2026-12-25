# T20-INTERACTIVE_MENU 测试矩阵

- 状态：已完成（R2）
- 设计：[T20-INTERACTIVE_MENU 设计](../architecture/T20_INTERACTIVE_MENU.md)

| 验收项 | 内容 | 证据 | 状态 |
| --- | --- | --- | --- |
| MENU-A1 | 菜单入口/顺序 | TTY 无参数进入菜单；Input file generation 为首项；非 TTY 保持用法错误；`--menu` 已移除 | `tests/test_cli.py` 菜单入口用例 | Passed |
| MENU-A2 | 菜单导航 | 编号选择、`0` 返回/退出、`q`、无效选择、EOF | `tests/test_cli.py` 的菜单用例 | Passed |
| MENU-A3 | 等价命令 | 菜单执行 Help/Version/命令前打印等价命令行；带选项命令分行显示 | `test_menu_version_entry`、`test_tty_menu_runs_equivalent_cli`、`test_menu_inspect_builds_cli_argv` | Passed |
| MENU-A4 | 状态化 Input file generation | K-points、Task 设置后返回菜单仍保留；摘要更新；最终 argv 正确包含直接 k 点参数 | `test_menu_config_init_remembers_settings` | Passed |
| MENU-A5 | 错误边界 | 命令失败不退出菜单；无 k 点时写配置被菜单阻止 | 菜单流程的 `ctx.execute` 返回码处理与 `_action_config_init` 分支 | Passed |
| MENU-A6 | 输入简写 | 选择项支持数字、唯一前缀；必填项设置前显示 `(required)`，设置后显示当前模式 | `test_menu_config_init_remembers_settings` 使用数字/前缀并检查标记 | Passed |
| MENU-A7 | 执行后退出 | 业务命令成功后退出菜单；失败/取消留在菜单；Help/Version 返回 | `test_menu_config_init_remembers_settings`、`test_menu_inspect_builds_cli_argv` | Passed |
| MENU-A8 | 输入校验与重试 | 三数值字段拒绝缺失项；生成矩阵等非法格式拒绝并重试；提示区覆盖旧提示 | `test_menu_retries_invalid_three_number_input`、`test_menu_retries_invalid_generators` | Passed |
| MENU-A9 | 提示布局 | 选择项分行显示；当前上下文块持续显示；输入从新行 `> ` 开始 | `test_menu_config_init_remembers_settings` 的提示输出断言 | Passed |
| MENU-A10 | 覆盖输出开关 | 独立 Overwrite 菜单项；摘要显示 yes/no；开启后 argv 含 --force | `test_menu_overwrite_is_a_separate_option` | Passed |
| MENU-A11 | 所有多步骤表单摘要 | inspection、bands/DOS、derive、结构操作显示 Current settings；nscf/PAO 设置可见 | `test_menu_inspect_builds_cli_argv`、`test_menu_bands_extract_form`、`test_menu_derive_pao_defaults`、`test_menu_derive_nscf_pao_settings`、`test_menu_pao_model_forms`、`test_menu_config_check_form`、`test_menu_config_apply_form`、`test_menu_structure_supercell`、`test_menu_kpoint_auto_path_explains_pbc`、`test_menu_kpoint_pbc_summary_explains_periodicity`、`test_menu_advanced_dftu_form_does_not_crash`、`test_menu_pao_properties_form` | Passed |
| MENU-A12 | 执行失败保留设置 | 命令失败后留在当前表单，设置不丢；覆盖和文件缺失错误可见 | `test_menu_structure_failure_keeps_form_settings`、`test_menu_inspect_missing_file_keeps_form_settings`、`test_menu_pao_property_failure_keeps_form_settings` | Passed |
| MENU-A13 | 命令/错误/warning 标识与清除 | 命令预览 `>>>`，错误 `!!! ERROR`，Hint `HINT`，warning `*** WARNING`；新命令执行时清除旧块 | `test_menu_clears_previous_command_and_error_block`、`test_menu_structure_failure_keeps_form_settings`、`test_menu_inspect_missing_file_keeps_form_settings`、`test_menu_warning_uses_warning_prefix`、`test_menu_command_hint_names_current_form_options`、`test_menu_cli_hint_names_matching_option`、`test_menu_cli_hint_falls_back_to_numbered_options`、`test_menu_cli_hint_can_point_to_parent_menu_option`、`test_menu_hint_uses_diagnostic_color` | Passed |
| MENU-A14 | 颜色与终端兼容 | 只在交互终端使用基础 ANSI 颜色；NO_COLOR/TERM=dumb/CLICOLOR=0 关闭 | `test_menu_clears_previous_command_and_error_block`、`test_menu_disables_color_from_environment`、`test_menu_validation_error_is_red_in_tty`、`test_menu_config_init_validation_error_is_form_managed` | Passed |
| MENU-A15 | 参数校验提示 | K 点缺失、目标任务缺失、k 点片段缺失、配置片段缺失、原子未选、错误的任务约束都显示为可清除的红色 `!!! ERROR` 提示，并在 `HINT` 中给出菜单编号 | `test_menu_config_init_validation_error_is_form_managed`、`test_menu_derive_missing_target_task_notice`、`test_menu_derive_missing_kpoint_notice`、`test_menu_config_apply_missing_fragment_notice`、`test_menu_structure_fix_missing_atoms_notice`、`test_menu_cell_constraints_wrong_task_notice` | Passed |
| MENU-A16 | PAO 独立入口 | 顶层 PAO input generation 提供 projection/U/V/properties 三个直接设置表单，properties 任务支持编号多选和范围输入，打印等价命令，失败保留设置 | `test_menu_pao_model_forms`、`test_menu_pao_properties_form`、`test_menu_pao_property_failure_keeps_form_settings` | Passed |
| MENU-A17 | 质量门 | 完整 pytest、ruff check、ruff format --check | 下方执行证据 | Passed |

## 执行证据

- `tests/test_cli.py`：`61 passed`。
- 全量测试：`746 passed`。
- `ruff check .`：`All checks passed!`。
- `ruff format --check .`：`171 files already formatted`。
