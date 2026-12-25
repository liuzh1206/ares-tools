# T34-SCALAR_FERMI 状态

- 状态：已完成（R1）
- 任务：`T34-SCALAR_FERMI`

## 实现结果

- `plotting/bands.py`：能带图统一使用标量 `fermi_energy_ha`；bands 文件无标量字段时取
  up/down 的平均；所有自旋子图使用同一个 `E_F`。
- `plotting/dos.py`：DOS/PDOS 统一使用标量 `target_fermi_energy_ev`（缺失时用
  `source_fermi_energy_ev`），每张图只画一条 Fermi 线。
- 测试：自旋能带共享标量平移、标量字段优先、自旋 DOS/PDOS 只有一条 Fermi 线。
- 更新 `T08`/`T32` 契约；解析和导出中的自旋 Fermi 字段保持不变。

## 验证

- 目标测试：`tests/test_plotting.py`、`tests/test_plot_cli.py` 52 passed。
- 全量测试：819 passed。
- `ruff check .` / `ruff format --check .`：通过；215 files already formatted。
- cicd：提交 `835cc1a` 构建的 wheel 更新到 `plot-window-venv`；52 个绘图测试通过；
  O2 自旋能带/DOS/PDOS 图已确认使用单个标量 Fermi。记录见
  `~/Documents/plot-tests-fermi/README.md`。
