# T11-CONFIG_CHECK 测试

- 任务：`T11-CONFIG_CHECK`
- 当前阶段：已完成（R2）
- 设计：[T11-CONFIG_CHECK 设计](../architecture/T11_CONFIG_CHECK.md)

## 验收矩阵

| 编号 | 验收项 | 测试位置 | 状态 |
| --- | --- | --- | --- |
| CFC-A1 | 输入与词表 | `test_real_scf_fixture_passes`、`test_invalid_toml_is_reported_as_invalid_input`、`test_unknown_field_is_a_warning` | Passed |
| CFC-A2 | 必需项 | `test_missing_species_is_an_error`、`test_species_required_and_type_rules`、`test_kpoints_required_type_and_range_rules`、`test_dftu_rule_violations` | Passed |
| CFC-A3 | k 点 | `test_kpoints_required_type_and_range_rules`、`test_gamma_kpoints_reject_extra_known_fields`、`test_reduced_kpoints_accepts_generators_and_float_shift`、`test_reduced_kpoints_validation`、`test_bands_and_nscf_kpoints_policy` | Passed |
| CFC-A4 | 数值/一致性 | `test_system_type_and_range_rules`、`test_spin_consistency`、`test_scan_requires_libxc`、`test_optics_save_eigen_is_rejected`、`test_md_is_a_warning` | Passed |
| CFC-A5 | CLI/JSON | `tests/test_config_check_cli.py` 全部用例、`test_report_json_shape`、`test_check_does_not_modify_the_file` | Passed |
| CFC-A6 | 质量门 | 下方执行证据 | Passed |

## 夹具计划

- 复用 T04 SCF 输入夹具，并在临时目录构造缺字段、坏类型、坏 k 点、DFTU 和输出开关用例。
- 只使用本地 TOML 和 Python 标准库；ARES 不参与默认测试。
- 检查器测试同时验证文件字节不变。

## 执行证据

- 目标测试：`.venv/bin/python -m pytest tests/test_config_check.py tests/test_config_check_cli.py -q`：
  `64 passed`。
- 全量测试：`.venv/bin/python -m pytest -q`：`719 passed`。
- `ruff check .`：`All checks passed!`。
- `ruff format --check .`：`124 files already formatted`。
- JSON 报告字段顺序为 `schema`、`file`、`ok`、`errors`、`warnings`；issue 字段固定为
  `code`、`path`、`message`、`hint`。
- 检查器为只读；测试覆盖缺失文件退出 5、TOML/词表错误和检查错误退出 3、仅 unknown
  警告退出 0。
- 未调用 ARES；不读取结构或赝势。
