# T10-CONFIG_DERIVE 测试

- 任务：`T10-CONFIG_DERIVE`
- 当前阶段：已完成（R2）；CLI 入口已由 T25 移除
- 设计：[T10-CONFIG_DERIVE 设计](../architecture/T10_CONFIG_DERIVE.md)
- 测试矩阵：[T10 验收项](../architecture/T10_CONFIG_DERIVE.md#7-验收与测试矩阵)

## 验收矩阵

| 编号 | 验收项 | 测试位置 | 状态 |
| --- | --- | --- | --- |
| CFD-A1 | 源回读与基础复制 | `tests/test_config_derive.py` 源输出/未知字段/路径用例；`test_derived_input_fills_missing_basic_settings`、`test_derived_hybrid_input_defaults_symmetry_off` | Passed |
| CFD-A2 | 目标任务变换（含 relax→scf、SCF→固定势） | `test_derive_all_target_tasks_from_scf`、`test_self_contained_target_accepts_non_scf_source`、`test_fixed_potential_target_rejects_non_scf_source` | Passed |
| CFD-A3 | 自包含覆盖 | `test_structure_override_revalidates_source_species`、`test_species_override_preserves_per_species_fields`、`test_self_contained_numeric_overrides`、`test_xc_override_preserves_other_selector` | Passed |
| CFD-A4 | 固定势约束 | `test_fixed_target_rejects_source_state_overrides`、`test_fixed_target_rejects_source_state_overrides` | Passed |
| CFD-A5 | 固定势任务细节 | `test_kpoints_required_and_mode_checked_for_bands_and_nscf`、`test_dos_reuses_source_kpoints_or_uses_fragment`、`test_nbnd_is_not_increased_automatically` | Passed |
| CFD-A6 | 输出/警告 | `test_source_output_is_not_inherited_and_warns`、`test_written_output_has_task_out_section_and_roundtrips`、`test_output_safety_and_force`、`test_source_structure_and_vpairs_are_protected` | Passed |
| CFD-A7 | 质量门/ARES | 下方执行证据 | Passed |

## 夹具计划

- 复用 T04 SCF 夹具和 T03 结构夹具，并在临时目录构造源配置、片段和覆盖结构。
- 固定势任务测试使用真实 SCF 源配置和临时 k 点/光学片段。
- ARES 输入解析检查使用 `ares dump-input <input.toml>`，不把 ARES 加入默认测试依赖。

## 执行证据

- 目标测试：`.venv/bin/python -m pytest tests/test_config_derive.py -q`：`56 passed`。
- 全量测试：`.venv/bin/python -m pytest -q`：`1151 passed`。
- `ruff check .`：`All checks passed!`。
- `ruff format --check .`：`304 files already formatted`。
- 真实 ARES `dump-input`：从 T04 SCF 夹具派生的 `bands`、`nscf`、`relax`、
  `scf-from-relax` 和带源 `[OUT]` 的 `optics` 共 5 份配置均退出 0。
- 仅验证 ARES 输入解析/规范化；未运行完整 SCF，也不把 ARES 加入默认测试依赖。
