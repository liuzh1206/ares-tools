# T33-PLOT_WINDOW 状态

- 状态：已完成（R1）
- 任务：`T33-PLOT_WINDOW`

## 实现结果

- `plot_bands` 增加可选 `energy_min`/`energy_max`，默认不设置；有窗口时只设置 y 轴范围。
- `bands plot` 增加 `--energy-window MIN MAX`，默认不设置；不增加 `--energy-unit`；窗口按
  当前纵轴 eV 坐标解释。
- 窗口不删除数据行；无 Fermi 能时使用绝对能量。
- 更新 `T08` 绘图契约、`T32` 的后续说明和 `USAGE` 示例。

## 验证

- 目标测试：`tests/test_plotting.py`、`tests/test_plot_cli.py` 50 passed。
- 全量测试：817 passed。
- `ruff check .` / `ruff format --check .`：通过；211 files already formatted。
- cicd：提交 `a782b1c` 的 build 在 `plot-window-venv` 中安装；50 个绘图测试通过；Si 能带
  用 `--energy-window -5 5` 生成 `results/bands_si_window.png`。记录见
  `~/Documents/plot-tests-window/README.md`。
