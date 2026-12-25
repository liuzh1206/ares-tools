# T35-WIDE_EXPORT 测试

| ID | 行为 | 测试 | 结果 |
| --- | --- | --- | --- |
| WIDE-A1 | 能带非自旋宽表 | `test_to_wide_dataset_bands` | 待执行 |
| WIDE-A2 | 能带自旋宽表合并同一 k 点 | `test_to_wide_dataset_bands_spin` | 待执行 |
| WIDE-A3 | 能带筛选与相对 Fermi | `test_to_wide_dataset_bands_relative_to_fermi` | 待执行 |
| WIDE-A4 | DOS 总宽表/自旋宽表 | `test_to_wide_dataset_dos`、`test_to_wide_dataset_dos_spin` | 待执行 |
| WIDE-A5 | PDOS 通道宽表 | `test_to_wide_dataset_pdos` | 待执行 |
| WIDE-A6 | 宽表 CSV/TSV 不带注释头 | `test_bands_wide_csv_is_plain`、`test_dos_wide_csv_is_plain` | 待执行 |
| WIDE-A7 | `--relative-to-fermi` 必须有 `--wide` | `test_wide_relative_to_fermi_requires_wide` | 待执行 |
| WIDE-A8 | 现有长表/CLI 回归 | 现有 `tests/test_bands.py`、`tests/test_dos.py`、`tests/test_*_cli.py` | 待执行 |
