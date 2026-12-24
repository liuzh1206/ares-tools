# T06-EXTRACT_DOS 测试矩阵

- 当前阶段：已完成（R2）
- 设计：[T06-EXTRACT_DOS 设计](../architecture/T06_EXTRACT_DOS.md)
- 状态：[T06-EXTRACT_DOS 状态](../implementation-notes/T06-EXTRACT_DOS_STATUS.md)

## 验收矩阵

| 验收项 | 内容 | 期望 | 证据 | 状态 |
| --- | --- | --- | --- | --- |
| DOS-A1 | 总 DOS 读取 | 真实标量 4 列/自旋 6 列、Fermi 头、单位和 nspin 正确 | `test_read_total_scalar_real`、`test_read_total_spin_real` | Passed |
| DOS-A2 | PDOS 读取 | 真实标量/自旋 PDOS、`# channel=...`、标签、spilling、自旋附加列正确 | `test_read_projected_scalar_real`、`test_read_projected_spin_real`、`test_read_projected_optional_channel_angles_and_j_mj` | Passed |
| DOS-A3 | 自旋选择 | 标量只允许 `all`；自旋 up/down 选择正确列/通道，标量或不匹配报错 | `test_to_dataset_dos_spin_selection`、`test_to_dataset_pdos_spin_selection`、`test_to_dataset_scalar_rejects_spin_selection`、`test_to_dataset_pdos_spin_requires_matching_channels` | Passed |
| DOS-A4 | Dataset/export | 列、单位、metadata、kind、CSV/TSV/JSON 和原始精度正确 | `test_to_dataset_*`、`test_default_csv_to_stdout`、`test_tsv_format`、`tests/test_export.py` | Passed |
| DOS-A5 | 输入选择/CLI | `--kind` 优先级、`--file`、`--spin`、`--format`/`-o`/`--force` 正确 | `test_default_total_dos`、`test_kind_pdos`、`test_spin_*`、`test_explicit_file_and_kind`、`test_output_file_and_overwrite_rules` | Passed |
| DOS-A6 | 验证边界 | 缺失/坏文件、坏头/错列/坏行/非有限值、kind 不一致、stdout 纯净、非 TTY 和退出码正确 | `test_invalid_dos_files`、`test_invalid_pdos_files`、`test_read_kind_mismatch`、`test_no_available_artifact_is_an_artifact_error`、`test_default_selection_does_not_scan_for_unlisted_pdos`、`test_subprocess_non_tty_does_not_wait` | Passed |
| DOS-A7 | 输出安全/质量门 | 原子写、不覆盖已有文件除非 `--force`、不覆盖源输入；完整测试和 ruff 通过 | `tests/test_fs.py`、`test_output_file_and_overwrite_rules`、`test_refuses_to_overwrite_the_selected_input_artifact`；下方执行证据 | Passed |

## 夹具计划

- `pdos_si_gamma/`：真实 Si 标量 PDOS 运行，包含 `.dos.dat`（4 列）和 `.pdos.dat`
  （32 个通道）。
- `pdos_o2_spin/`：真实 O₂ 共线自旋 PDOS 运行，包含 `.dos.dat`（6 列）和 `.pdos.dat`
  （16 个自旋通道和自旋附加列）。
- 夹具包含输入、报告、`.dos.dat`、`.pdos.dat`；不提交日志、`.eigen.dat`、密度/波函数/WFC、
  结构或赝势输入。报告中的机器相关路径改为相对路径。
- 夹具来源、输入/输出和校验和见下节和夹具目录 README。

## 夹具实际记录

- `pdos_si_gamma/`：基于真实 Si SCF 态的标量 PDOS 运行（NCPP），能量范围 -10～10 eV、
  0.5 eV 步长；含 32 个投影通道。校验和：

```text
ares.toml       62dbbf8f0354065afed9b99a0e49ce6332a275f37d61c72f12f0620edd499bd9
ares.json       e11795096dab87e83cf96b9c4884385ac7246a170eba7ff9f26d9940fddd72f4
ares.dos.dat    5e859037dfc182491f161f129dfca392d8553ec63935c9d55cf534e9f555a501
ares.pdos.dat   739886ef1f9cbac2765492243dd9f435fe4b25d5b554f47cd59f8ababad5851f
```

- `pdos_o2_spin/`：基于真实 O₂ 自旋 SCF 态的自旋 PDOS 运行（PAW，nspin=2，显式 2 个 k 点），
  能量范围 -10～20 eV、0.5 eV 步长；含 16 个自旋通道和自旋总 DOS 列。校验和：

```text
ares.toml       50b541c0d65418a840671a2e4f9263b24b1feb2cd5a8d3c7a057c64b61a19f66
ares.json       991fdcb76d2e859511bf65a08466966f292af5d3661ad2b070217c17d506817b
ares.dos.dat    7230188e07812e53a9492ef58f4d8a5b82a63ffc9996280c1af1382265eaeefa
ares.pdos.dat   98a702e74964163b808ec9e68241cf0b22525e6b63ca1e9a6717d24bad949a1a
```

- 夹具报告中的机器相关路径已改为相对路径；未改变数值、结构、状态和产物顺序。

## 执行证据

- 目标测试：`.venv/bin/python -m pytest tests/test_dos.py tests/test_dos_cli.py -q`：
  `60 passed`。
- 全量测试：`.venv/bin/python -m pytest -q`：`289 passed`。
- `ruff check .`：`All checks passed!`。
- `ruff format --check .`：`87 files already formatted`。
- CLI smoke：`dos extract` 文本/JSON/TSV、默认总 DOS、`--kind pdos`、标量/自旋选择、
  `--file`、`-o`/`--force` 和源文件保护均已验证。
