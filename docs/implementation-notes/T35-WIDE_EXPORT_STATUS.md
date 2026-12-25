# T35-WIDE_EXPORT 状态

- 状态：已完成（R3）
- 任务：`T35-WIDE_EXPORT`

## 实现结果

- `core/units.py` 提供共享 `HARTREE_TO_EV`；绘图和 CLI 使用同一换算常量。
- `core/export.py` 的 `render_dataset` 支持 `include_metadata=False`，宽表 CSV/TSV 不再写
  `#` 元数据头；增加 `dat` 空格分隔格式，默认保留 `#` 元数据注释。
- `results/bands.py` 增加 `to_wide_dataset`：`kline`、`bandN`、自旋后缀、可选相对 Fermi。
- `results/dos.py` 增加 `to_wide_dataset`：总 DOS 的 `energy_ev,dos` / 自旋列，以及 PDOS
  的通道列。
- `bands extract` 和 `dos extract` 增加 `--wide`、`--relative-to-fermi`；保留原长表行为。
- 更新 T05/T06 设计入口和 `USAGE` 示例。
- `bands extract`/`dos extract` 的 `--format dat` 直接输出空格分隔、带 `#` 注释的
  `.dat` 表；长表和宽表都保留元数据注释。

## 验证

- 目标测试：`tests/test_bands.py`、`tests/test_dos.py`、`tests/test_export.py`、
  `tests/test_bands_cli.py`、`tests/test_dos_cli.py` 共 156 passed。
- 全量测试：846 passed。
- `ruff check .` / `ruff format --check .`：通过；220 files already formatted。
- cicd：提交 `8ce2935` 的 wheel 安装到 `plot-window-venv`；156 个相关测试通过；Si 能带
  和 DOS/PDOS `.dat` 宽表已用 CLI 生成。记录见 `~/Documents/dat-export-tests/README.md`。
