# T34-SCALAR_FERMI 测试

| ID | 行为 | 测试 | 结果 |
| --- | --- | --- | --- |
| FERMI-A1 | 自旋能带使用同一标量 E_F | `test_plot_bands_spin_uses_scalar_fermi_shift` | 通过 |
| FERMI-A2 | 标量字段优先于 up/down | `test_plot_bands_spin_prefers_scalar_fermi` | 通过 |
| FERMI-A3 | 自旋 DOS 只画一条 Fermi 线 | `test_plot_dos_spin_is_mirrored` | 通过 |
| FERMI-A4 | 自旋 PDOS 只画一条 Fermi 线 | `test_plot_pdos_spin_is_mirrored` | 通过 |
| FERMI-A5 | 现有绘图/CLI 回归 | 现有 `tests/test_plotting.py`、`tests/test_plot_cli.py` | 通过 |
| FERMI-A6 | CLI 从 JSON 报告读取标量 E_F | `test_bands_plot_uses_report_scalar_fermi`、`test_inspect_real_fixture` | 通过 |
| FERMI-A7 | `plot_bands` 显式标量覆盖 | `test_plot_bands_uses_fermi_override` | 通过 |

## 执行证据

- 目标测试：`.venv/bin/python -m pytest tests/test_plotting.py tests/test_plot_cli.py -q`：
  54 passed。
- 全量测试：`.venv/bin/python -m pytest -q`：821 passed。
- `ruff check .`：All checks passed。
- `ruff format --check .`：215 files already formatted。
- cicd：`~/Documents/plot-tests-fermi-report/` 下用提交 `f739819` 的 wheel 运行绘图测试：
  54 passed；O2 自旋输出在 `manual-plots/`，DOS 只有一条标量 Fermi 线。记录见
  `~/Documents/plot-tests-fermi-report/README.md`。
