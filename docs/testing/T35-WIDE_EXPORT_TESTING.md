# T35-WIDE_EXPORT 测试

| ID | 行为 | 测试 | 结果 |
| --- | --- | --- | --- |
| WIDE-A1 | 能带非自旋宽表 | `test_to_wide_dataset_bands` | 通过 |
| WIDE-A2 | 能带自旋宽表合并同一 k 点 | `test_to_wide_dataset_bands_spin`、`test_bands_wide_spin_columns` | 通过 |
| WIDE-A3 | 能带筛选与相对 Fermi | `test_to_wide_dataset_bands_relative_to_fermi`、`test_bands_wide_relative_to_fermi` | 通过 |
| WIDE-A4 | DOS 总宽表/自旋宽表 | `test_to_wide_dataset_dos`、`test_to_wide_dataset_dos_spin`、`test_to_wide_dataset_dos_spin_selection` | 通过 |
| WIDE-A5 | PDOS 通道宽表 | `test_to_wide_dataset_pdos`、`test_to_wide_dataset_pdos_spin_selection`、`test_dos_wide_pdos_columns` | 通过 |
| WIDE-A6 | 宽表 CSV/TSV 不带注释头 | `test_bands_wide_csv_is_plain`、`test_dos_wide_csv_is_plain` | 通过 |
| WIDE-A7 | `--relative-to-fermi` 必须有 `--wide` | `test_wide_relative_to_fermi_requires_wide`、`test_dos_wide_relative_to_fermi_requires_wide` | 通过 |
| WIDE-A8 | 现有长表/CLI 回归 | 现有 `tests/test_bands.py`、`tests/test_dos.py`、`tests/test_*_cli.py` | 通过 |
| WIDE-A9 | 宽表 JSON 保留宽列元数据 | `test_bands_wide_json_has_metadata` | 通过 |
| WIDE-A10 | 无 Fermi 时拒绝相对 Fermi | `test_to_wide_dataset_bands_relative_requires_fermi` | 通过 |
| WIDE-A11 | `.dat` 空格分隔并带 `#` 注释 | `test_render_dat_is_space_delimited`、`test_bands_wide_dat_has_comments`、`test_dos_wide_dat_has_comments` | 通过 |
| WIDE-A12 | `.dat` 默认命名和自旋拆文件 | `test_dat_default_name_and_spin_split`（bands/dos） | 通过 |

## 执行证据

- 目标测试：`tests/test_bands.py`、`tests/test_dos.py`、`tests/test_export.py`、
  `tests/test_bands_cli.py`、`tests/test_dos_cli.py`：163 passed。
- 全量测试：`.venv/bin/python -m pytest -q`：858 passed。
- `ruff check .`：All checks passed。
- `ruff format --check .`：通过。
- cicd：`~/Documents/dat-export-tests/` 下用提交 `8ce2935` 的 wheel 运行相关测试：
  156 passed；在 Si 工作目录生成能带/DOS/PDOS `.dat` 宽表。记录见
  `~/Documents/dat-export-tests/README.md`。
