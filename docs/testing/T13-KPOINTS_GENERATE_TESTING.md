# T13-KPOINTS_GENERATE 测试

- 任务：`T13-KPOINTS_GENERATE`
- 当前阶段：R1（实现完成，待 R2）
- 设计：[T13-KPOINTS_GENERATE 设计](../architecture/T13_KPOINTS_GENERATE.md)

## 验收矩阵

| 编号 | 验收项 | 测试位置 | 状态 |
| --- | --- | --- | --- |
| KPG-A1 | 手动 line 路径 | `test_line_fragment_preserves_labels_and_missing_labels`、`test_manual_path_rejects_invalid_or_discontinuous_input`、`test_cli_line_from_text_and_file` | Passed |
| KPG-A2 | gamma/automatic/spacing/explicit | `test_gamma_fragment_is_minimal`、`test_automatic_fragment_fields_and_shift`、`test_spacing_fragment_fields`、`test_explicit_fragment_does_not_normalize_weights`、`test_explicit_points_reject_invalid_weights_or_rows` | Passed |
| KPG-A3 | reduced | `test_reduced_fragment_fields`、`test_parse_generators_checks_non_singular_basis`、`test_generators_reject_invalid_matrices`、`test_cli_reduced_to_stdout` | Passed |
| KPG-A4 | 输出与安全写入 | `test_cli_output_file_and_force`、`test_cli_does_not_overwrite_points_source`、`test_cli_missing_input_files_are_io_errors` | Passed |
| KPG-A5 | CLI 与错误 | `tests/test_kpoints_cli.py` 全部用例、`test_build_fragment_rejects_wrong_mode_options` | Passed |
| KPG-A6 | `config check` reduced 同步 | `test_reduced_kpoints_accepts_generators_and_float_shift`、`test_reduced_kpoints_validation` | Passed |
| KPG-A7 | 质量门 | 下方执行证据 | Passed |

## 夹具计划

- 使用临时文本文件和临时 k 点文件，不伪造 ARES 运行夹具；显式点的 ARES 语义来自
  `INPUT_REFERENCE.md` 的 `mode=explicit` 约束。
- `reduced` 的字段和校验语义来自 ARES `crates/ares-io/src/kpoints.rs` 与
  `crates/ares-io/src/config/codes.rs`；测试不调用 ARES。
- 覆盖：
  - 六种模式成功输出；
  - 自动网格、间距、显式权重和 reduced 生成矩阵的非法值；
  - 手动路径标签、无标签、相邻节点重合、断点；
  - 模式专属参数混用；
  - stdout、文件、覆盖保护、源文件保护；
  - `config check` reduced 的正例和负例。

## 执行证据

- 目标测试：`.venv/bin/python -m pytest tests/test_kpoints.py tests/test_kpoints_cli.py tests/test_config_check.py -q`：
  `102 passed`。
- 全量测试：`.venv/bin/python -m pytest -q`：`615 passed`。
- `ruff check .`：`All checks passed!`。
- `ruff format --check .`：`124 files already formatted`。
- 输出边界：stdout 只含 `[KPTS]` 片段；文件写入使用原子替换；已有输出需 `--force`；
  `--points`/`--path-file` 源文件不能被输出覆盖。
- `config check` 覆盖 reduced 的合法矩阵/浮点 shift、缺字段、错形状、奇异矩阵和非法 shift。
