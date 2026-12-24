# T03-STRUCTURES 开放问题

- 阶段：任务已完成（R2）
- 结论：没有阻塞实现的开放问题。

## 已决定

### T03-OQ-01：内部坐标单位

- 决定：晶格和 Cartesian 坐标内部使用 Bohr，与 ARES 内部约定一致；提供 Å 只读属性。
- 影响：`Structure` 的 `lattice_bohr`、`positions_fractional` 为主数据；
  `lattice_angstrom`、`positions_cartesian_bohr`、`positions_cartesian_angstrom` 为派生属性。

### T03-OQ-02：运动标志的缺省表示

- 决定：`movement_flags` 始终保留并与原子数等长；输入未写标志时该原子三个方向为
  `True`（自由）。不额外记录输入是否写过 `Selective dynamics`。
- 影响：后续配置生成可直接读取逐轴自由标志。

### T03-OQ-03：是否从物种标签推断原子序数

- 决定：不推断。结构层保留物种标签和物种下标；元素/原子序数由赝势和后续映射负责。
- 影响：`ares.cell` 的物种标签可以保持自定义名称，不会因不是元素符号而被结构读取拒绝。
