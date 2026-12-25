# T39-PAO_PLOTS 实现状态

- 状态：已完成
- 任务：`T39-PAO_PLOTS`
- 设计：[T39_PAO_PLOTS](../architecture/T39_PAO_PLOTS.md)

## 阶段

| 阶段 | 范围 | 状态 |
| --- | --- | --- |
| R0 | 设计、类型矩阵、夹具计划和边界 | 已完成 |
| R1 | 独立 PAO 绘图模块、现有四类迁移、kind 分派 | 已完成 |
| R2 | PDOS、带/占据、光谱类 | 已完成 |
| R3 | 输运类 | 已完成 |
| R4 | 拓扑/响应类 | 已完成 |
| R5 | `cond_*`/`linresp.*` 和注册表 | 已完成；输入配置驱动参数集合 |

## 实现结果

- `plotting/pao.py` 已独立接手 PAO 绘图；`plotting/optics.py` 只接受 `OpticsData`。
- `PAO_PLOT_KINDS` 覆盖 23 个已注册结果类型；`cond`/`linresp` 通过
  `PAO_PARAMETERIZED_PLOT_KINDS` 和 `PAO_ALL_PLOT_KINDS` 提供给 `--kind`/菜单。
- `cond` 的组件由 `pao_conductivity_components`/`nspin` 推导；`linresp` 的 label 由
  `pao_topology_mode`、`pao_linear_response_kind`、`pao_linear_response_components`
  和 `pao_linear_response_t_odd` 推导。`--component`/`--spin`/`--label` 只做过滤，
  `--file` 仍是单表覆盖入口。
- `cond` 的 spin 后缀使用 ARES 的 0 基索引；`nspin=2` 为 `_0`/`_1`，`nspin=1/4`
  为单个 `_0`。菜单 PAO plot 表单提供 `Column`/`Temperature`/`Mu`/`Spin`/`Label`。
- `pao plot` 支持 `--column`、`--temperature`、`--mu`；`(T, mu)` 表默认热图，可切片。
- `pdos-manifest` 继续只提取、不绘图。
