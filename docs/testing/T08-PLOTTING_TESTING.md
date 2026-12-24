# T08-PLOTTING 测试矩阵

- 当前阶段：已完成（R2；能带/DOS，光学暂缓）
- 设计：[T08-PLOTTING 设计](../architecture/T08_PLOTTING.md)
- 状态：[T08-PLOTTING 状态](../implementation-notes/T08-PLOTTING_STATUS.md)
- 用户决定：跳过 T07 光学；本轮只验能带和 DOS/PDOS 绘图。

## 验收矩阵

| 验收项 | 内容 | 期望 | 证据 | 状态 |
| --- | --- | --- | --- | --- |
| PLT-A1 | 公共行为 | 默认 Agg/只保存；PNG/PDF/SVG；`--show` 显式；路径/格式/覆盖安全；matplotlib 惰性导入 | `tests/test_plotting.py`、`tests/test_plot_optional.py` | Passed |
| PLT-A2 | 能带图 | `BandData` 路径坐标/节点/Fermi/自旋子图，`EigenData` k 索引和 Fermi；不重算路径 | `test_plot_bands_schema_1`、`test_plot_bands_spin_schema_2`、`test_plot_eigen_uses_index_axis`、`test_plot_bands_formats` | Passed |
| PLT-A3 | DOS/PDOS 图 | 总 DOS/PDOS、自旋、通道标签、能量窗、Fermi 线；不重算/平滑/平移 | `test_plot_dos_*`、`test_plot_pdos_*`、`test_plot_dos_energy_window*` | Passed |
| PLT-A4 | 光学图 | T07/T08 光学绘图按用户要求暂缓 | 暂缓 | 暂缓 |
| PLT-A5 | 测试 | 存在 matplotlib 时 Agg smoke；缺失时核心导入/提取/CLI 不受影响且绘图退出 6；无显示不弹窗 | `test_core_import_and_extraction_without_matplotlib`、`test_plot_command_reports_missing_matplotlib`、`test_cli_parser_is_available_without_matplotlib`、`test_plot_headless_show_does_not_raise` | Passed |
| PLT-A6 | 输出安全/质量门 | 原子写、覆盖需 `--force`、不覆盖源输入；完整测试和 ruff 通过 | `tests/test_fs.py`、`test_plot_existing_output_requires_force`、`test_plot_refuses_to_overwrite_the_selected_input_artifact`；下方执行证据 | Passed |

## 夹具计划

- 复用 T05 的真实 `bands_si_gamma/`、`bands_o2_spin/`、`scf_si_gamma/` 数据。
- 复用 T06 的真实 `pdos_si_gamma/`、`pdos_o2_spin/` 数据。
- 不新增二进制夹具；测试图片写入临时目录。
- 真实夹具来源和校验和见 T05/T06 测试文档和夹具 README。

## 执行证据

- 目标测试：`.venv/bin/python -m pytest tests/test_fs.py tests/test_plotting.py
  tests/test_plot_cli.py tests/test_plot_optional.py -q`：`48 passed`。
- 全量测试：`.venv/bin/python -m pytest -q`：`332 passed`。
- `ruff check .`：`All checks passed!`。
- `ruff format --check .`：`94 files already formatted`。
- Agg smoke：真实 T05 能带/eigen、T06 总 DOS/PDOS 的标量和自旋数据均生成 PNG；PNG/PDF/SVG
  格式已覆盖。
- 输出安全：已有图片无 `--force` 拒绝，`--force` 替换；解析到所选源输入产物的路径拒绝。
- 可选依赖：阻断 matplotlib 时核心导入、`bands extract` 和 CLI 帮助可用；`bands plot`/
  `dos plot` 退出 6 并提示 `python -m pip install "ares-tools[plot]"`。
- 无显示环境：`--show` 不弹窗，仍保存文件；默认 Agg/只保存路径已覆盖。
