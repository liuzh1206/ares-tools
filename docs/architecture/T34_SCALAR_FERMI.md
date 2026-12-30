# T34-SCALAR_FERMI 设计

- 状态：已完成（R2）
- 任务：`T34-SCALAR_FERMI`
- 依据：[T08-PLOTTING](T08_PLOTTING.md)、[T32-PLOT_AXES](T32_PLOT_AXES.md)
- 依赖：`T08-PLOTTING`、`T32-PLOT_AXES`

## 1. 背景

ARES 的共线自旋文件可以同时保存标量 Fermi 能和 `fermi_up`/`fermi_down` 通道值；固定
总磁矩时两个通道值可以不同，标量字段是 ARES 的显示平均值（文件头标记
`scalar_fermi=display_mean_only`）。用户要求绘图统一使用标量 Fermi 能，不画两条 Fermi
能级。

## 2. 规则

- 能带图：
  - `bands plot` 从 ARES JSON 报告的 `summary.fermi_energy_ha` 读取标量 `E_F`，传给
    `plot_bands` 的标量覆盖参数；不解析 `.log`；
  - 独立调用 `plot_bands` 时，优先使用显式标量覆盖参数；否则用数据中的标量字段；bands
    文件没有标量字段但 up/down 都存在时，取二者算术平均；
  - 同一坐标轴内的所有自旋曲线使用同一个标量 `E_F` 平移，不再按自旋分别平移；
  - Fermi 参考线在平移后的 0 处。
- `EigenData` 优先使用标量 `fermi_energy_ev`，否则使用 `fermi_energy_ha`；不按自旋拆分。
- DOS/PDOS：
  - 优先使用标量 `target_fermi_energy_ev`，否则 `source_fermi_energy_ev`；
  - 不再使用 `target_fermi_up_ev`/`target_fermi_down_ev`；
  - 每张图只画一条竖直 Fermi 线。
- 解析器和导出数据中的自旋 Fermi 字段保持不变；本任务只改绘图显示。

## 3. 非目标

- 不删除或废弃 `fermi_up_ha`/`fermi_down_ha`、`target_fermi_up_ev`/`target_fermi_down_ev`
  的读取和导出。
- 不改变 extract 命令、报告 schema 或能带/DOS 数值。
- 不改变能量窗口、自旋镜像布局和输出格式。

## 4. 验收

- 自旋能带图的 spin 1/spin 2 曲线在同一坐标轴内使用同一个标量 `E_F` 平移。
- 自旋 DOS/PDOS 图只出现一条标量 Fermi 线。
- CLI 优先使用 JSON 报告标量；独立 API 优先使用显式标量，其次数据标量，最后使用
  up/down 平均值。
- 现有绘图和 CLI 测试继续通过。
