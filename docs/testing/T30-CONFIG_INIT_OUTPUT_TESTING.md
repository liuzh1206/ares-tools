# T30-CONFIG_INIT_OUTPUT 测试

| ID | 行为 | 测试 | 结果 |
| --- | --- | --- | --- |
| OUT-A1 | scf 默认输出 `scf.toml` | `test_init_writes_task_named_default` | 通过 |
| OUT-A2 | relax/vc-relax/md 使用任务名 | `test_init_other_tasks_use_task_named_default` | 通过 |
| OUT-A3 | 菜单默认输出随任务名 | `test_menu_config_init_remembers_settings` | 通过 |
| OUT-A4 | 显式 `-o` 保持有效 | 现有 `tests/test_config_init_cli.py` | 通过 |

## 证据

- 全量测试：804 passed。
- `ruff check .` / `ruff format --check .`：通过；199 files already formatted。
