# T20-INTERACTIVE_MENU 测试矩阵

- 状态：已完成（R2）
- 设计：[T20-INTERACTIVE_MENU 设计](../architecture/T20_INTERACTIVE_MENU.md)

| 验收项 | 内容 | 证据 | 状态 |
| --- | --- | --- | --- |
| MENU-A1 | 菜单入口/顺序 | TTY 无参数进入菜单；SCF/relax input generation 为首项、NSCF / PAO input generation 为第二项；非 TTY 保持用法错误；`--menu` 已移除 | `tests/test_cli.py` 菜单入口用例 | Passed |
| MENU-A2 | 菜单导航 | 编号选择、`0` 返回/退出、`q`、无效选择、EOF | `tests/test_cli.py` 的菜单用例 | Passed |
| MENU-A3 | 等价命令 | 菜单执行 Help/Version/命令前打印等价命令行；带选项命令分行显示 | `test_menu_version_entry`、`test_tty_menu_runs_equivalent_cli`、`test_menu_inspect_builds_cli_argv` | Passed |
| MENU-A4 | 状态化 SCF/relax input generation | K-points、Task 设置后返回菜单仍保留；摘要更新；最终 argv 正确包含直接 k 点参数 | `test_menu_config_init_remembers_settings` | Passed |
| MENU-A5 | 错误边界 | 命令失败不退出菜单；无 k 点时写配置被菜单阻止 | 菜单流程的 `ctx.execute` 返回码处理与 `_action_config_init` 分支 | Passed |
| MENU-A6 | 输入简写 | 选择项支持数字、唯一前缀；必填未设置字段红色、设置后绿色，设置后显示当前模式 | `test_menu_config_init_remembers_settings`、`test_menu_config_init_field_colors` | Passed |
| MENU-A7 | 执行后退出 | 业务命令成功后退出菜单；失败/取消留在菜单；Help/Version 返回 | `test_menu_config_init_remembers_settings`、`test_menu_inspect_builds_cli_argv` | Passed |
| MENU-A8 | 输入校验与重试 | 三数值字段拒绝缺失项；生成矩阵等非法格式拒绝并重试；提示区覆盖旧提示 | `test_menu_retries_invalid_three_number_input`、`test_menu_retries_invalid_generators` | Passed |
| MENU-A9 | 提示布局 | 选择项分行显示；当前上下文块持续显示；输入从新行 `> ` 开始 | `test_menu_config_init_remembers_settings` 的提示输出断言 | Passed |
| MENU-A10 | 覆盖输出开关 | 独立 Overwrite 菜单项；摘要显示 yes/no；开启后 argv 含 --force | `test_menu_overwrite_is_a_separate_option` | Passed |
| MENU-A11 | 所有多步骤表单摘要 | inspection、bands/DOS、NSCF、PAO、结构操作显示 Current settings；任务和设置可见 | `test_menu_inspect_builds_cli_argv`、`test_menu_bands_extract_form`、`test_menu_nscf_default`、`test_menu_nscf_attach_pao`、`test_menu_nscf_optics_direct`、`test_menu_pao_model_forms`、`test_menu_config_check_form`、`test_menu_config_apply_form`、`test_menu_structure_supercell`、`test_menu_kpoint_auto_path_explains_pbc`、`test_menu_kpoint_pbc_summary_explains_periodicity`、`test_menu_advanced_dftu_form_does_not_crash`、`test_menu_pao_properties_form` | Passed |
| MENU-A12 | 执行失败保留设置 | 命令失败后留在当前表单，设置不丢；覆盖和文件缺失错误可见 | `test_menu_structure_failure_keeps_form_settings`、`test_menu_inspect_missing_file_keeps_form_settings`、`test_menu_nscf_failure_keeps_form_settings`、`test_menu_pao_property_failure_keeps_form_settings` | Passed |
| MENU-A13 | 命令/错误/note/warning 标识与清除 | 命令预览 `>>>`，错误 `!!! ERROR`，Hint `HINT`，note `*** NOTE`，warning `*** WARNING`；新命令执行时清除旧块 | `test_menu_clears_previous_command_and_error_block`、`test_menu_structure_failure_keeps_form_settings`、`test_menu_inspect_missing_file_keeps_form_settings`、`test_menu_note_does_not_flip_confirmation`、`test_menu_warning_uses_warning_prefix`、`test_menu_command_hint_names_current_form_options`、`test_menu_cli_hint_names_matching_option`、`test_menu_cli_hint_falls_back_to_numbered_options`、`test_menu_cli_hint_can_point_to_parent_menu_option`、`test_menu_hint_uses_diagnostic_color` | Passed |
| MENU-A14 | 颜色与终端兼容 | 只在交互终端使用基础 ANSI 颜色；NO_COLOR/TERM=dumb/CLICOLOR=0 关闭 | `test_menu_clears_previous_command_and_error_block`、`test_menu_disables_color_from_environment`、`test_menu_validation_error_is_red_in_tty`、`test_menu_config_init_validation_error_is_form_managed` | Passed |
| MENU-A15 | 参数校验提示 | K 点缺失、目标任务缺失、k 点缺失、配置片段缺失、原子未选、错误的任务约束都显示为可清除的红色 `!!! ERROR` 提示，并在 `HINT` 中给出菜单编号 | `test_menu_config_init_validation_error_is_form_managed`、`test_menu_nscf_missing_kpoint_notice`、`test_menu_config_apply_missing_fragment_notice`、`test_menu_pao_properties_rejects_scf_source`、`test_menu_structure_fix_missing_atoms_notice`、`test_menu_cell_constraints_wrong_task_notice` | Passed |
| MENU-A16 | NSCF 独立入口 | 顶层第二项 NSCF / PAO input generation 覆盖 nscf/bands/dos/pdos/optics，k 点直接生成，含 PAO 附加和 optics 设置 | `test_menu_nscf_default`、`test_menu_nscf_attach_pao`、`test_menu_nscf_optics_direct`、`test_menu_nscf_missing_kpoint_notice` | Passed |
| MENU-A17 | PAO 输入入口 | `NSCF / PAO input generation` 菜单直接提供 projection/U/V/properties 三个直接设置表单，properties 任务支持编号多选和范围输入，并提供 Function parameters 子菜单；打印等价命令，失败保留设置 | `test_menu_pao_model_forms`、`test_menu_pao_properties_form`、`test_menu_pao_property_function_parameters`、`test_menu_pao_property_failure_keeps_form_settings` | Passed |
| MENU-A18 | 输入生成确认与 note/warning 预检 | 生成前显示最终命令、note 和 warning；只有 warning 把默认改为 `[y/N]`，note 或无 warning 使用 `[Y/n]`；取消返回表单并保留设置；提示不阻断 | `test_menu_note_does_not_flip_confirmation`、`test_menu_nscf_preflight_warnings_force_continue`、`test_menu_nscf_preflight_warning_defaults_to_no`、`test_menu_no_warnings_defaults_to_yes`、`test_menu_pao_model_preflight_warnings` | Passed |
| MENU-A19 | 字段与摘要状态颜色 | 必填未设置红色、已设置绿色、默认不着色；默认字段被用户设置后绿色；摘要同步；非 TTY/NO_COLOR 等关闭颜色 | `test_menu_field_colors_show_required_and_user_set_states`、`test_menu_config_init_field_colors`、`test_menu_structure_summary_colors`、`test_menu_disables_color_from_environment` | Passed |
| MENU-A20 | 编号枚举 | 泛函/杂化泛函和 XC backend 显示编号选项，菜单输入不再使用自由文本 | `test_menu_numbered_functional_and_xc_choices` | Passed |
| MENU-A21 | 折行清除 | 长命令行和长诊断在窄终端折行后按实际显示行数清除，不残留重复首行 | `test_menu_clears_wrapped_command_diagnostic` | Passed |
| MENU-A22 | 诊断折行对齐 | 长 ERROR/WARNING/HINT 在 TTY 下按词折行，续行与正文起始列对齐；非 TTY 保持整行 | `test_menu_wraps_long_error_and_hint_with_aligned_continuations`、`test_menu_wraps_command_diagnostic_continuations` | Passed |
| MENU-A23 | 质量门 | 完整 pytest、ruff check、ruff format --check | 下方执行证据 | Passed |
| MENU-A24 | Bands/DOS 表单定位字段 | Config/Prefix/Outdir/File 进入等价 argv；提取表单 dat/宽表/Fermi；plot 表单 File | `test_menu_bands_extract_form`、`test_menu_bands_plot_locator_form`、`test_menu_dos_plot_locator_form` | Passed |
| MENU-A25 | 自动 prefix 与歧义错误色 | Config/Directory 自动识别唯一 prefix；目录多 prefix 且未指定时 Prefix 字段/摘要红色 | `test_menu_bands_plot_autofills_prefix_from_config`、`test_menu_bands_plot_autofills_prefix_from_directory`、`test_menu_prefix_error_color_for_ambiguous_directory` | Passed |
| MENU-A26 | Source SCF 自动字段与颜色 | 自动填入 K-points/NBND 但不变绿；手动设置后变绿；生成输入保留未显示源态 | `test_menu_nscf_autofills_source_kpoints_and_nbnd`、`test_menu_nscf_auto_values_stay_neutral_until_manual`、`test_nscf_generates_from_scf` | Passed |
| MENU-A27 | bands 的 SCF k 点警告色 | bands 计算选定 SCF 后 K-points 字段和摘要使用 warning 色，含源 line 路径 | `test_menu_bands_kpoints_warns_after_scf_source`、`test_menu_bands_warns_for_auto_source_line_kpoints` | Passed |
| MENU-A28 | line 模式 k 点提问顺序与 Shift 校验 | `line` 先问 Path source（`1=auto`、`2=text`、`3=file`），再填路径/PBC，最后问每段点数；automatic/spacing 的 Shift 只接受 0/1，reduced 接受相对生成矢量的偏移（如 `0.25 0 0`） | `test_menu_kpoint_auto_path_explains_pbc`、`test_menu_kpoint_shift_validation` | Passed |
| MENU-A29 | 命令确认保留状态 | 生成命令确认页在命令预览后显示当前表单的 `Current settings` 摘要，便于核对参数；取消后仍回到原表单 | `test_menu_nscf_preflight_warnings_force_continue`、`test_menu_nscf_preflight_warning_defaults_to_no` | Passed |
| MENU-A30 | 任意提示返回/退出 | 字段提示、嵌套子菜单、表单选择、命令确认、顶层菜单中 `:b` 返回上一级（顶层退出），`:q` 退出；字段编辑中断时恢复该项编辑前的草稿，其他设置保留 | `test_menu_back_at_field_prompt_returns_to_form`、`test_menu_back_discards_partial_kpoint_edit`、`test_menu_back_from_advanced_submenu`、`test_menu_back_at_form_select_returns_to_parent`、`test_menu_back_cancels_command_confirmation`、`test_menu_back_from_structure_file_prompt`、`test_menu_q_at_field_prompt_quits`、`test_menu_back_at_root_exits` | Passed |
| MENU-A31 | 固定快捷键提示 | 菜单启动时固定提示行只打印一次，位于动态刷新区域之外，不随表单/提示重绘重复打印 | `test_menu_fixed_help_hint_is_printed_once` | Passed |

## 执行证据

- `tests/test_cli.py`：`100 passed`。
- 全量测试：`1170 passed`。
- `ruff check .`：`All checks passed!`。
- `ruff format --check .`：通过。
