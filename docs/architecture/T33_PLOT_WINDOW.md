# T33-PLOT_WINDOW 设计

- 状态：进行中（R0）
- 任务：`T33-PLOT_WINDOW`
- 依据：[T08-PLOTTING](T08_PLOTTING.md)、[T32-PLOT_AXES](T32_PLOT_AXES.md)
- 依赖：`T08-PLOTTING`、`T32-PLOT_AXES`

## 1. 背景

`dos plot` 已有可选的 `--energy-window`，`bands plot` 目前始终显示数据的全部能量范围。
能带纵轴已经是 `E - E_F`，用户需要在不重新读取或改写数据的前提下临时只看某个能量区间。

## 2. 规则

- `bands plot` 增加可选的 `--energy-window MIN MAX`；默认不设置，显示全部数据。
- 窗口单位是 eV，语义跟随当前纵轴：
  - 数据有 Fermi 能：窗口为 `E - E_F` 的范围；
  - 数据没有 Fermi 能：窗口为绝对能量 `E` 的范围。
- 窗口只设置纵轴显示范围，不删除行、不重算能量、不改变能带连接、不写回数据。
- CLI 要求窗口的两个边界同时给出；边界必须有限且 `MIN <= MAX`，否则按输入/用法错误处理。
- `plot_bands` Python API 增加可选 `energy_min`/`energy_max`，默认都为 `None`；传值时遵循
  与 CLI 相同的 eV 语义和校验。
- `dos plot` 现有的能量窗口、单位和默认行为不变。

## 3. 非目标

- 不设置任何默认窗口，不自动选带隙/费米附近的窗口。
- 不增加 `--energy-unit` 给能带图；能带纵轴本身是 eV。
- 不增加 DOS 展宽、平滑、能带筛选、颜色/图例改动。
- 不改变 `bands extract` 的能量窗口语义。

## 4. 验收

- 不传窗口时输出与 T32 一致。
- 传入合法窗口时 y 轴范围等于指定值，数据行和曲线不被过滤。
- 非法窗口报错，不写图片。
- 现有绘图和 CLI 测试继续通过；cicd 上重新验证能带窗口图片。
