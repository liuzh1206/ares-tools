# T14-KPOINTS_AUTO 测试

- 任务：`T14-KPOINTS_AUTO`
- 当前阶段：R1（实现完成，待 R2）
- 设计：[T14-KPOINTS_AUTO 设计](../architecture/T14_KPOINTS_AUTO.md)

## 验收矩阵

| 编号 | 验收项 | 测试位置 | 状态 |
| --- | --- | --- | --- |
| KPA-A1 | ASE 结构转换与路径 | `test_ase_auto_path_3d_cubic_uses_first_segment_and_warns` | Passed |
| KPA-A2 | 1D/2D/3D 与 `--pbc` | `test_ase_auto_path_low_dimensional_pbc`、`test_ase_auto_path_rejects_invalid_pbc`、`test_cli_auto_path_2d_reports_pbc` | Passed |
| KPA-A3 | 多字符标签与多段 warning | `test_ase_auto_path_does_not_split_multi_character_labels`、`test_ase_auto_path_3d_cubic_uses_first_segment_and_warns` | Passed |
| KPA-A4 | CLI、输出和源保护 | `test_cli_auto_path_3d`、`test_cli_auto_path_protects_structure_source`、`test_cli_auto_path_missing_structure_is_io_error` | Passed |
| KPA-A5 | 错误与质量门 | `test_cli_auto_path_option_errors`、下方执行证据 | Passed |

## 夹具计划

- 使用临时 `ares.cell` 文本构造 3D cubic、2D square/hex、1D line 和 monoclinic 结构，不伪造
  ARES 运行输出。
- 真实 ASE 作为运行时后端；测试记录安装版本，不调用 ARES。
- 覆盖：
  - ASE 默认路径、标签和节点坐标；
  - `--pbc` 默认/2D/1D、非法值、全零；
  - 多段路径 warning、非默认 pbc warning；
  - CLI stdout/文件、`--force`、结构源保护；
  - 自动/手动路径互斥、非 line 使用、缺结构/`npoints`。

## 执行证据

- 目标测试：`.venv/bin/python -m pytest tests/test_kpoints_auto.py tests/test_kpoints_auto_cli.py -q`：
  `14 passed`。
- 全量测试：`.venv/bin/python -m pytest -q`：`629 passed`。
- `ruff check .`：`All checks passed!`。
- `ruff format --check .`：`130 files already formatted`。
- ASE 版本：`3.29.0`；测试未调用 ARES。
- 路径覆盖：3D cubic（2 段，取第一段）、2D hex/square、1D line、monoclinic 多字符标签；
- 多段/非默认 pbc warning 可见；结构源文件不被 `--force` 覆盖；非法 pbc、缺结构/`npoints`、
  自动/手动路径混用均拒绝。
