# T08-PLOTTING 测试矩阵

- 当前阶段：R1
- 设计：[T08-PLOTTING 设计](../architecture/T08_PLOTTING.md)
- 状态：[T08-PLOTTING 状态](../implementation-notes/T08-PLOTTING_STATUS.md)
- 用户决定：跳过 T07 光学；本轮只验能带和 DOS/PDOS 绘图。

## 验收矩阵

| 验收项 | 内容 | 期望 | 证据 | 状态 |
| --- | --- | --- | --- | --- |
| PLT-A1 | 公共行为 | 默认 Agg/只保存；PNG/PDF/SVG；`--show` 显式；路径/格式/覆盖安全；matplotlib 惰性导入 | 待实现 | 待验证 |
| PLT-A2 | 能带图 | `BandData` 路径坐标/节点/Fermi/自旋子图，`EigenData` k 索引和 Fermi；不重算路径 | 待实现 | 待验证 |
| PLT-A3 | DOS/PDOS 图 | 总 DOS/PDOS、自旋、通道标签、能量窗、Fermi 线；不重算/平滑/平移 | 待实现 | 待验证 |
| PLT-A4 | 光学图 | T07/T08 光学绘图按用户要求暂缓 | 暂缓 | 暂缓 |
| PLT-A5 | 测试 | 存在 matplotlib 时 Agg smoke；缺失时核心导入/提取/CLI 不受影响且绘图退出 6；无显示不弹窗 | 待实现 | 待验证 |
| PLT-A6 | 输出安全/质量门 | 原子写、覆盖需 `--force`、不覆盖源输入；完整测试和 ruff 通过 | 待实现 | 待验证 |

## 夹具计划

- 复用 T05 的真实 `bands_si_gamma/`、`bands_o2_spin/`、`scf_si_gamma/` 数据。
- 复用 T06 的真实 `pdos_si_gamma/`、`pdos_o2_spin/` 数据。
- 不新增二进制夹具；测试图片写入临时目录。
- 真实夹具来源和校验和见 T05/T06 测试文档和夹具 README。

## 执行证据

R0 阶段尚无实现测试；R1/R2 完成后在此记录目标测试、完整检查、可选依赖测试和图片格式证据。
