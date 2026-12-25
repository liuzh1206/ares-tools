# T36-ARTIFACT_LOOKUP 测试记录

- 状态：已完成
- 测试文件：`tests/test_bands_cli.py`、`tests/test_dos_cli.py`、
  `tests/test_plot_cli.py`、`tests/test_artifacts.py`

## 验收测试

| 编号 | 场景 | 测试 | 结果 |
| --- | --- | --- | --- |
| LOOKUP-01 | 报告存在时优先报告 artifact | 现有 `test_default_eigen_when_report_has_only_eigen` 等 | 通过 |
| LOOKUP-02 | 报告缺失时按配置 outdir/prefix 找规范文件 | `test_uses_config_prefix_when_report_is_missing` | 通过 |
| LOOKUP-03 | 只给 outdir 且只有一个 prefix | `test_outdir_search_finds_unique_prefix` | 通过 |
| LOOKUP-04 | outdir 多个 prefix 报错 | `test_outdir_search_multiple_prefixes_is_an_error` | 通过 |
| LOOKUP-05 | 无配置时显式 `--file` | `test_explicit_file_without_config`、`test_bands_plot_explicit_file_without_config` | 通过 |
| LOOKUP-06 | 报告未列出时可找规范 PDOS | `test_default_selection_uses_canonical_pdos_when_report_does_not_list_it` | 通过 |
| LOOKUP-07 | 绘图命令复用相同规则 | `test_bands_plot_uses_canonical_file_when_report_is_missing`、`test_dos_plot_uses_canonical_file_when_report_is_missing` | 通过 |
| LOOKUP-08 | 找不到产物仍报 artifact 错误 | `test_no_available_artifact_is_an_artifact_error`、`test_bands_plot_missing_artifact_is_an_artifact_error` | 通过 |
| LOOKUP-09 | inspect 仍为报告中心 | 现有 inspect/报告测试 | 通过 |
| LOOKUP-10 | 显式 prefix 消除 outdir 歧义 | `test_prefix_disambiguates_outdir` | 通过 |
| LOOKUP-11 | 菜单表单暴露定位字段和绘图文件字段 | `test_menu_bands_extract_form`、`test_menu_bands_plot_locator_form`、`test_menu_dos_plot_locator_form` | 通过 |
| LOOKUP-12 | 配置 prefix 可消除 outdir 多 prefix 歧义 | `test_config_prefix_disambiguates_outdir` | 通过 |
| LOOKUP-13 | 菜单自动识别 prefix、多 prefix 错误色 | `test_menu_bands_plot_autofills_prefix_from_config`、`test_menu_bands_plot_autofills_prefix_from_directory`、`test_menu_prefix_error_color_for_ambiguous_directory`、`test_detect_data_prefix_*` | 通过 |

## 执行证据

```text
.venv/bin/python -m pytest -q
867 passed
.venv/bin/ruff check .
All checks passed!
.venv/bin/ruff format --check .
通过
```
