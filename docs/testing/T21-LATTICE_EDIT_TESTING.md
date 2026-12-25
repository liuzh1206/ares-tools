# T21-LATTICE_EDIT 测试矩阵

- 状态：已完成（R2）
- 设计：[T21-LATTICE_EDIT 设计](../architecture/T21_LATTICE_EDIT.md)

| 验收项 | 内容 | 证据 | 状态 |
| --- | --- | --- | --- |
| LATT-A1 | `ares.cell` 写回 | `test_render_structure_round_trip`、`test_render_structure_omits_flags_when_all_atoms_are_free`、`test_render_structure_requires_species_grouping` | Passed |
| LATT-A2 | 写回覆盖保护 | `test_write_structure_refuses_source_and_requires_force`、`test_structure_output_safety_and_input_guard` | Passed |
| LATT-A3 | 超胞 | `test_supercell_keeps_species_grouped_and_flags`、`test_structure_supercell_cli` | Passed |
| LATT-A4 | 固定原子 | `test_fix_atoms_supports_axis_combinations`、`test_structure_fix_axes_cli`、`test_structure_cli_rejects_invalid_atoms_and_axes` | Passed |
| LATT-A5 | 真空层/居中 | `test_vacuum_adds_thickness_on_each_side_and_centers`、`test_vacuum_can_target_another_cell_axis`、`test_align_z_centers_without_changing_cell`、`test_structure_vacuum_and_align_cli` | Passed |
| LATT-A6 | vc-relax 晶格约束 | `test_vc_relax_cell_dofree`、`test_derive_vc_relax_cell_dofree`、`test_cli_vc_relax_cell_dofree`、`test_cli_cell_dofree_for_vc_relax`、`test_menu_derive_cell_dofree` | Passed |
| LATT-A7 | CLI/菜单 | `test_structure_cli.py`、`test_menu_structure_supercell`、`test_menu_structure_vacuum_axis`、`test_menu_structure_file_persists`、`test_menu_structure_failure_keeps_form_settings`、`test_structure_operation_default_output_names` | Passed |
| LATT-A8 | 质量门 | 全量 pytest、ruff check、ruff format --check | Passed |

## 执行证据

- `tests/test_structure_edit.py`：`10 passed`。
- `tests/test_structure_cli.py`：`5 passed`。
- `tests/test_cli.py`：`61 passed`（含结构菜单、真空轴向和 vc-relax 菜单用例）。
- 全量测试：`746 passed`。
- `ruff check .`：`All checks passed!`。
- `ruff format --check .`：`171 files already formatted`。
