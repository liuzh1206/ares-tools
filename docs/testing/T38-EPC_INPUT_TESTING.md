# T38-EPC_INPUT 测试记录

- 状态：已完成
- 任务：`T38-EPC_INPUT`
- 设计：[T38_EPC_INPUT](../architecture/T38_EPC_INPUT.md)

## 计划验收

| 编号 | 场景 | 计划证据 | 结果 |
| --- | --- | --- | --- |
| T38-A01 | ARES 源到 `elph` 输入 | `test_epc_input_generates_elph_from_ares_source`、`test_epc_input_uses_default_output_name`：`structFile` 相对输出目录、`dftCode=ares`、默认方法/阶段/文件名和网格 | 通过 |
| T38-A02 | 超导分支 | `test_epc_input_generates_superconductor_without_source`：不写源/阶段/网格键 | 通过 |
| T38-A03 | 对角/非对角约束 | `test_epc_input_diagonal_requires_supermatrix`：缺矩阵失败，合法矩阵生成 `superMatrix` | 通过 |
| T38-A04 | `--set`、覆盖保护和预检 | `test_epc_input_set_and_key_validation`、`test_epc_input_requires_source_for_phonon_and_elph`、`test_epc_input_refuses_overwrite_without_force`、`test_epc_input_dry_run_validates_without_writing` | 通过 |
| T38-A05 | 顶层菜单和输入表单 | `test_menu_lists_result_entries`、`test_menu_epc_input_generation_form`、`test_menu_epc_input_uses_dry_run_preflight`、`test_epc_input_generates_elph_from_ares_source` | 通过 |
| T38-A06 | Python API | `test_epc_input_api_load_modify_write`、`test_epc_input_api_from_ares_and_superconductor`、`test_epc_input_load_native_ares_epc_syntax`、`test_public_api_exports` | 通过 |
| T38-A07 | 功能默认值 | `test_epc_input_feature_defaults_for_phonon`、`test_epc_input_feature_defaults_for_elph`、`test_epc_input_feature_defaults_keep_explicit_values`、`test_epc_input_eliashberg_defaults`、`test_epc_input_set_feature_fills_defaults` | 通过 |
| T38-A08 | 常用默认配置 | `test_epc_input_phonon_profile_defaults`、`test_epc_input_elph_profile_defaults`、`test_epc_input_superconductor_profile_defaults`、`test_epc_input_profile_keeps_explicit_overrides`、`test_epc_input_diagonal_phonon_profile_omits_fine_mesh_features`、`test_epc_input_elph_scf_profile_omits_scf_kpoints_mode` | 通过 |
| T38-A09 | 相对源路径和注释开关 | `test_epc_input_struct_file_is_relative_to_output_directory`、`test_epc_input_defaults_to_phonon_and_relative_source`、`test_epc_input_render_and_write_can_omit_comments` | 通过 |

## 夹具来源

- ARES 源：仓库内 `tests/fixtures/ares_runs/scf_si_gamma/ares.toml`，由 ARES 输入
  生成测试使用；测试只把它作为 `structFile` 源。
- ARES-EPC 键清单和默认值参考：ARES-EPC `7907333` 的 `src/inputKeys.h`、
  `docs/en/user/03_reference/input_and_interfaces.md` 和 `utils/submit.py`；没有把
  ARES-EPC 的完整运行输出放进本任务的夹具。
- T44-EPC_V1_SYNC 已把键清单、默认值和 `tests/fixtures/epc/input_keys.txt` 同步到
  ARES-EPC `10eba0bd`（v1.0.0）的 88 键，并新增旧键拒绝测试；见
  [T44-EPC_V1_SYNC 测试](T44-EPC_V1_SYNC_TESTING.md)。
- 测试不执行 ARES-EPC；生成的文本只验证结构、键和显式约束。

## 当前证据

```text
.venv/bin/python -m pytest -q
984 passed
```
