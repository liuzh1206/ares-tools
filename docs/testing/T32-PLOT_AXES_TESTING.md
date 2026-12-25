# T32-PLOT_AXES 测试

| ID | 行为 | 测试 | 结果 |
| --- | --- | --- | --- |
| AXES-A1 | 能带横轴刻度和范围 | `test_plot_bands_x_axis_uses_high_symmetry_nodes` | 通过 |
| AXES-A2 | 能带纵轴减 Fermi | `test_plot_bands_energy_is_shifted_by_fermi`、`test_plot_eigen_energy_is_shifted_by_fermi` | 通过 |
| AXES-A3 | 无自旋 DOS 从 0 开始 | `test_plot_dos_scalar_axis_starts_at_zero`、`test_plot_pdos_scalar_axis_starts_at_zero` | 通过 |
| AXES-A4 | 自旋 DOS 0 上下镜像 | `test_plot_dos_spin_is_mirrored` | 通过 |
| AXES-A5 | 自旋 PDOS 0 上下镜像 | `test_plot_pdos_spin_is_mirrored` | 通过 |
| AXES-A6 | DOS Fermi 线竖直 | `test_plot_dos_scalar_axis_starts_at_zero` | 通过 |
| AXES-A7 | 现有输出格式/CLI 测试 | 现有 `tests/test_plotting.py`、`tests/test_plot_cli.py` | 通过 |

## 执行证据

- 目标测试：`.venv/bin/python -m pytest tests/test_plotting.py -q`：30 passed。
- 全量测试：`.venv/bin/python -m pytest -q`：812 passed。
- `ruff check .`：All checks passed。
- `ruff format --check .`：207 files already formatted。
- cicd 实跑：Si `relax → scf → bands → dos`，四条输入通过 `config check`；relax 报告
  `converged: true`；SCF 5 步收敛；bands 121 k 点、8 带；DOS 2218 能量点、8 带；
  能带/总 DOS/PDOS 图均生成。远程记录见
  `/home/wxl/Documents/test/scf/si-toolgen-relax-scf-bands-dos/README.md`。
- 自旋布局：cicd 上用 O2 自旋夹具生成总 DOS 和 PDOS 图，纵轴以 0 为中心，自旋向下为
  负值；文件在 `~/Documents/arestools/smoke/0.3.1/results-plot-axes/`。
- 绘图全量测试：cicd 上运行 `tests/test_plotting.py` 和 `tests/test_plot_cli.py`，
  45 passed；并手工生成 bands/DOS/PDOS 的 PNG/PDF/SVG、自旋、eigen fallback 和
  Ha/eV 能量窗输出，文件在 `~/Documents/plot-tests-0.3.1/manual-plots/`。记录见
  `~/Documents/plot-tests-0.3.1/README.md`。现有绘图入口只有 `bands plot` 和
  `dos plot`；光学绘图仍为 T08 范围外。
