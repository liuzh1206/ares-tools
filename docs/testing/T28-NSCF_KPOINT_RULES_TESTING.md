# T28-NSCF_KPOINT_RULES 测试

| ID | 行为 | 测试 | 结果 |
| --- | --- | --- | --- |
| KPT-A1 | `nscf` 接受 gamma k 点 | `test_nscf_accepts_gamma_kpoints`、`test_menu_nscf_accepts_gamma_kpoints` | 通过 |
| KPT-A2 | `nscf` 接受 automatic k 点 | `test_kpoints_required_but_mode_only_checked_for_bands` | 通过 |
| KPT-A3 | `bands` 仍要求 `line`/`explicit` | `test_kpoints_required_but_mode_only_checked_for_bands`、`test_bands_and_nscf_kpoints_policy` | 通过 |
| KPT-A4 | `nscf` 仍要求提供 k 点 | `test_kpoints_required_but_mode_only_checked_for_bands` | 通过 |
| KPT-A5 | `dos` 的 `line` 模式只给 warning | `test_dos_line_kpoints_warns_not_rejects`、`test_line_kpoints_warns_outside_bands_and_nscf` | 通过 |
| KPT-A6 | config check 与生成器规则一致 | `test_bands_and_nscf_kpoints_policy` | 通过 |

## 证据

- 全量测试：799 passed。
- `ruff check .` / `ruff format --check .`：通过；190 files already formatted。
