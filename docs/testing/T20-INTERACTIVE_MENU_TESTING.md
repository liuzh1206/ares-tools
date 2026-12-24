# T20-INTERACTIVE_MENU 测试矩阵

- 状态：已完成（R2）
- 设计：[T20-INTERACTIVE_MENU 设计](../architecture/T20_INTERACTIVE_MENU.md)

| 验收项 | 内容 | 证据 | 状态 |
| --- | --- | --- | --- |
| MENU-A1 | 菜单入口/顺序 | TTY 无参数和 `--menu` 进入同一菜单；Input file generation 为首项；非 TTY 保持用法错误 | `tests/test_cli.py` 菜单入口用例 | Passed |
| MENU-A2 | 菜单导航 | 编号选择、`0` 返回/退出、`q`、无效选择、EOF | `tests/test_cli.py` 的菜单用例 | Passed |
| MENU-A3 | 等价命令 | 菜单执行 Help/Version/命令前打印等价命令行 | `test_menu_version_entry`、`test_tty_menu_runs_equivalent_cli` | Passed |
| MENU-A4 | 状态化 Input file generation | K-points、Task 设置后返回菜单仍保留；摘要更新；最终 argv 正确包含直接 k 点参数 | `test_menu_config_init_remembers_settings` | Passed |
| MENU-A5 | 错误边界 | 命令失败不退出菜单；无 k 点时写配置被菜单阻止 | 菜单流程的 `ctx.execute` 返回码处理与 `_action_config_init` 分支 | Passed |
| MENU-A6 | 输入简写 | 选择项支持数字、唯一前缀；必填项设置前显示 `(required)`，设置后显示当前模式 | `test_menu_config_init_remembers_settings` 使用数字/前缀并检查标记 | Passed |
| MENU-A7 | 执行后退出 | 业务命令成功后退出菜单；失败/取消留在菜单；Help/Version 返回 | `test_menu_config_init_remembers_settings`、`test_menu_inspect_builds_cli_argv` | Passed |
| MENU-A8 | 输入校验与重试 | 三数值字段拒绝缺失项；生成矩阵等非法格式拒绝并重试；提示区覆盖旧提示 | `test_menu_retries_invalid_three_number_input`、`test_menu_retries_invalid_generators` | Passed |
| MENU-A9 | 提示布局 | 选择项分行显示；当前上下文块持续显示；输入从新行 `> ` 开始 | `test_menu_config_init_remembers_settings` 的提示输出断言 | Passed |
| MENU-A10 | 覆盖输出开关 | 独立 Overwrite 菜单项；摘要显示 yes/no；开启后 argv 含 --force | `test_menu_overwrite_is_a_separate_option` | Passed |
| MENU-A11 | 质量门 | 完整 pytest、ruff check、ruff format --check | 下方执行证据 | Passed |

## 执行证据

- `tests/test_cli.py`：`28 passed`。
- 全量测试：`700 passed`。
- `ruff check .`：`All checks passed!`。
- `ruff format --check .`：`165 files already formatted`。
