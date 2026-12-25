# T33-PLOT_WINDOW 测试

| ID | 行为 | 测试 | 结果 |
| --- | --- | --- | --- |
| WINDOW-A1 | 不传窗口时默认全范围 | 现有 `test_plot_bands_schema_1`、`test_bands_plot_default_output` | 通过 |
| WINDOW-A2 | API 窗口只设置 y 轴 | `test_plot_bands_energy_window` | 通过 |
| WINDOW-A3 | 窗口不改动数据行 | `test_plot_bands_energy_window` | 通过 |
| WINDOW-A4 | 非法窗口拒绝并保持错误码 | `test_plot_bands_energy_window_invalid`、`test_bands_plot_energy_window_invalid` | 通过 |
| WINDOW-A5 | CLI 能带窗口输出 | `test_bands_plot_energy_window` | 通过 |
| WINDOW-A6 | 无 Fermi 时按绝对能量 | `test_plot_bands_energy_window_without_fermi_uses_absolute_energy` | 通过 |
| WINDOW-A7 | 现有绘图/CLI 回归 | 现有 `tests/test_plotting.py`、`tests/test_plot_cli.py` | 通过 |

## 执行证据

- 目标测试：`.venv/bin/python -m pytest tests/test_plotting.py tests/test_plot_cli.py -q`：
  50 passed。
- 全量测试：`.venv/bin/python -m pytest -q`：817 passed。
- `ruff check .`：All checks passed。
- `ruff format --check .`：211 files already formatted。
- cicd：`~/Documents/plot-tests-window/` 下用提交 `a782b1c` 的 build 运行
  `tests/test_plotting.py` 和 `tests/test_plot_cli.py`：50 passed；Si 实跑的
  `--energy-window -5 5` 输出在
  `~/Documents/test/scf/si-toolgen-relax-scf-bands-dos/results/bands_si_window.png`。
- 远程记录：`~/Documents/plot-tests-window/README.md`。
