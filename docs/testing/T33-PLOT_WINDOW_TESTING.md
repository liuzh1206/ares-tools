# T33-PLOT_WINDOW 测试

| ID | 行为 | 测试 | 结果 |
| --- | --- | --- | --- |
| WINDOW-A1 | 不传窗口时默认全范围 | 现有 `test_plot_bands_schema_1`、`test_bands_plot_default_output` | 待执行 |
| WINDOW-A2 | API 窗口只设置 y 轴 | `test_plot_bands_energy_window` | 待执行 |
| WINDOW-A3 | 窗口不改动数据行 | `test_plot_bands_energy_window` | 待执行 |
| WINDOW-A4 | 非法窗口拒绝并保持错误码 | `test_plot_bands_energy_window_invalid`、`test_bands_plot_energy_window_usage` | 待执行 |
| WINDOW-A5 | CLI 能带窗口输出 | `test_bands_plot_energy_window` | 待执行 |
| WINDOW-A6 | 现有绘图/CLI 回归 | 现有 `tests/test_plotting.py`、`tests/test_plot_cli.py` | 待执行 |
