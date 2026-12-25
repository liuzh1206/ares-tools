# T32-PLOT_AXES 状态

- 状态：已完成（R1）
- 任务：`T32-PLOT_AXES`

## 实现结果

- `plotting/bands.py`：`BandData` 横轴范围改为 `0..max(path_coordinate)`，有标签的节点
  作为横轴刻度；节点标签不再画在顶部；有 Fermi 能时能量改为 `E - E_F`。
- `plotting/dos.py`：DOS/PDOS 的 Fermi 线改为竖直；`nspin == 2` 时使用单轴，Spin up
  为正、Spin down 为负，纵轴以 0 为中心；`nspin == 1` 时纵轴从 0 开始。
- `tests/test_plotting.py`：新增能带刻度/范围、能带和 eigen 的 Fermi 平移、无自旋 DOS/PDOS
  纵轴、自旋 DOS/PDOS 镜像和 DOS Fermi 线方向测试。
- 更新 `T08_PLOTTING` 契约和开放问题入口，记录 T32 的后续轴规则。

## 验证

- 目标测试：`tests/test_plotting.py` 30 passed。
- 全量测试：812 passed。
- `ruff check .` / `ruff format --check .`：通过；207 files already formatted。
- cicd 测试：从提交 `349c9de` 构建本地 wheel，在 `plot-axes-venv` 中安装；用仅有的
  `ares.cell` 和 `Si.GGA_PBE-JTH.UPF` 生成并运行 relax/scf/bands/dos，生成能带、总 DOS
  和 PDOS 图；另用 O2 自旋夹具生成镜像 DOS/PDOS 图。远程测试记录见
  `/home/wxl/Documents/test/scf/si-toolgen-relax-scf-bands-dos/README.md`。
