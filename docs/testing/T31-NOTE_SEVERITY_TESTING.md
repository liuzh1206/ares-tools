# T31-NOTE_SEVERITY 测试

| ID | 行为 | 测试 | 结果 |
| --- | --- | --- | --- |
| NOTE-A1 | 自动路径断开段说明用 note | `test_cli_auto_path_3d` | 通过 |
| NOTE-A2 | 自动路径 PBC 说明用 note | `test_cli_auto_path_2d_reports_pbc` | 通过 |
| NOTE-A3 | 只有 note 时确认默认 `[Y/n]` | `test_menu_note_does_not_flip_confirmation` | 通过 |
| NOTE-A4 | warning 仍使用 `[y/N]` | 现有 `test_menu_nscf_preflight_warnings_force_continue` | 通过 |
| NOTE-A5 | note 不显示 warning HINT | `test_menu_note_does_not_flip_confirmation` | 通过 |

## 证据

- 全量测试：805 passed。
- `ruff check .` / `ruff format --check .`：通过；203 files already formatted。
