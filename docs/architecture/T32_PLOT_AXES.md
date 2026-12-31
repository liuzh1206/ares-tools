# T32-PLOT_AXES 设计

- 状态：已完成（R1）
- 任务：`T32-PLOT_AXES`
- 依据：[绘图设计](T08_PLOTTING.md)、[能带提取](T05_EXTRACT_BANDS.md)、
  [DOS 提取](T06_EXTRACT_DOS.md)
- 依赖：`T05-EXTRACT_BANDS`、`T06-EXTRACT_DOS`、`T08-PLOTTING`

## 1. 背景

当前能带图把高对称点标签画在顶部，横轴仍显示路径坐标；纵轴是绝对 `E (eV)`。
DOS/PDOS 的 Fermi 参考线错误地画成水平线，因此自旋 DOS 的纵轴出现负值；自旋图仍按
Spin up/Spin down 并排显示，没有利用 0 上下的对称布局。

## 2. 规则

### 能带图

- `BandData` 的横轴范围固定为 `0` 到最大 `path_coordinate`。
- 高对称点名称作为横轴刻度标签：只显示有 `label` 的节点（`G`/`Gamma` 渲染为 `$\Gamma$`），
  节点位置由 `k_index` 映射到 `path_coordinate`；不再在顶部重复写标签。
- 有 Fermi 能时，纵轴数据改为 `eigenvalue_ev - E_F`（T34 起所有自旋使用同一个标量
  Fermi 能），纵轴标题为 `$E - E_{\mathrm{F}}$ (eV)`，Fermi 参考线位于 `0`。
- 没有 Fermi 能时保留绝对能量，纵轴标题为 `Energy (eV)`。
- `EigenData` 仍用 `k_index` 作为横轴，但能量同样在可用时按 Fermi 平移。

### DOS/PDOS 图

- 横轴：有标量 Fermi 能时平移为 `$E - E_{\mathrm{F}}$ (eV)`，Fermi 参考线为竖直虚线画在 `0` 处；
  无 Fermi 能时保留绝对能量横轴且不画参考线。T34 起不再按自旋画两条线。
- 无自旋（`nspin == 1`）：纵轴从 0 开始。
- 有自旋（`nspin == 2`）：Spin up 画正值、Spin down 画负值，使用单个坐标轴；纵轴
  以 0 为中心对称。
- PDOS 仍保留全部通道；自旋通道按 `s_z` 分到正/负侧；通道图例保留原有标签和 channel
  编号，并增加自旋符号说明。

## 3. 非目标

- 不改变通道顺序和导出数据；DOS/PDOS 能量窗默认按 eV（可显式 `ha`）并相对 `E - E_F` 解释，用 `xlim` 控制显示。
- 不平滑、不重算 DOS、不改变费米值或数据模型。
- 不改变输出格式、覆盖规则和 `--show` 行为。

## 4. 验收

- 能带图横轴范围为 `0..max(path_coordinate)`，刻度显示高对称点名称，无顶部重复标签。
- 能带纵轴为 `E - E_F (eV)`，Fermi 在 0。
- 无自旋 DOS/PDOS 纵轴从 0 开始；有自旋时单个坐标轴、0 上下对称。
- DOS/PDOS 的 Fermi 参考线是竖直线。
- 现有绘图输出和 CLI 测试继续通过，全量测试和 Ruff 通过。
