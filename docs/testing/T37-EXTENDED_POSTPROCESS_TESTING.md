# T37-EXTENDED_POSTPROCESS 测试记录

- 状态：R1、R2 已完成；R3 待实现
- 任务：`T37-EXTENDED_POSTPROCESS`
- 设计：[T37_EXTENDED_POSTPROCESS](../architecture/T37_EXTENDED_POSTPROCESS.md)

## 计划验收

| 编号 | 场景 | 计划证据 | 结果 |
| --- | --- | --- | --- |
| T37-A01 | 原生 `.optics.dat` 表头、13 列和静态值 | `test_reads_native_optics_fixture`、`test_optics_to_dataset_keeps_columns_and_metadata` 及负例 | 通过 |
| T37-A02 | 原生光学导出和定位 | `test_optics_extract_json`、`test_optics_extract_default_csv`、`test_optics_extract_uses_config_canonical_file`、`test_optics_extract_writes_file_and_refuses_overwrite` | 通过 |
| T37-A03 | 原生光学绘图 | `test_optics_plot_default_output`、`test_optics_plot_component_and_part`、`test_optics_plot_refuses_to_overwrite_input` | 通过 |
| T37-A04 | PAO 常规结果表 | `test_reads_generic_pao_table`、`test_reads_pao_epsilon_table`、`test_pao_extract_generic_table`、`test_reads_pao_dos_and_pdos_tables` | 通过 |
| T37-A05 | PAO 特殊表头和通道元数据 | `test_reads_pao_dos_and_pdos_tables`（8 个 PDOS 通道和单位） | 通过 |
| T37-A06 | PAO kind 识别和定位 | `test_detects_pao_result_kinds`、`test_pao_extract_canonical_file_from_config`、`test_pao_extract_requires_kind_without_file`、`test_pao_extract_missing_artifact`、`test_model_tables_are_rejected` | 通过 |
| T37-A07 | PAO 第一阶段绘图 | `test_pao_plot_bands`、`test_pao_plot_dos_and_eps`、`test_pao_plot_unsupported_kind` | 通过 |
| T37-A08 | EPC frontmatter 和 YAML | 真实 `elph_alpha2f.dat`、`elph_total_lambda.yaml` fixture 测试 | 未执行 |
| T37-A09 | EPC 表格和 YAML 提取 | phonon spectrum/DOS/thermal、alpha2f、lambda 的列和单位测试 | 未执行 |
| T37-A10 | EPC 固定文件定位 | `--dir` + kind、`--file`、缺失文件和多块 broadening 测试 | 未执行 |
| T37-A11 | EPC 第一阶段绘图 | phonon spectrum/DOS/thermal/alpha2f 绘图 smoke 测试 | 未执行 |
| T37-A12 | 错误路径 | 不支持 schema、坏头、坏行、缺列和非 TTY 测试 | 未执行 |

## 夹具来源

- 原生光学：ARES2026 `d9745854e` 的 `crates/ares-io/src/spectrum/optics.rs` 写出的
  `.optics.dat`，来源记录到 R1 测试文档。
- PAO：ARES2026 `d9745854e` 的 `crates/ares-pao/src/pao/output.rs` 和
  `crates/ares-pao-cli/src/pao_spectrum/` 写出的结果表，具体样例在 R2 记录。
- EPC：ARES-EPC `7907333` 的 `example/03_superconductor/` 中的
  `elph_alpha2f.dat`、`elph_total_lambda.yaml`，其余样例在 R3 记录。

## 当前证据

当前证据：

```text
.venv/bin/python -m pytest -q
882 passed
```
