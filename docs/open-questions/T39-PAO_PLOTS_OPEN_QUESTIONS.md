# T39-PAO_PLOTS 待确认项

- 状态：已决定（R0）
- 依据：[T39_PAO_PLOTS](../architecture/T39_PAO_PLOTS.md)

## 已决定

- PAO 使用独立的 `plotting/pao.py`；`plotting/optics.py` 只保留原生 ARES 光学。
- 按表头家族分派；不把多轴表猜成一个通用曲线。
- `pdos-manifest` 只提取，不绘图。
- 不新增运行时依赖，不运行 `ares-pao`。
- 计划覆盖当前所有已注册 PAO 结果种类；`cond_*`/`linresp.*` 单独处理。

## 实现时确认

- `(T, mu)` 表默认画热图；`--temperature`/`--mu` 显式切片，`--column` 选择数值列。
- `sigma-dc` 默认 `sigma_xx`，`hall` 默认 `r_h_trace`，`nernst` 默认 `n_xxx`，
  `mobility` 默认 `mobility_xx`；可用 `--column` 覆盖。
- `cond`/`linresp` 从输入配置推导参数化文件集合；`--component`/`--spin`/`--label`
  只过滤已推导的集合，`--file` 仍是单表覆盖入口。不做无配置的模糊目录搜索。
- `cond` 的 spin 后缀按 ARES 的 0 基索引；`nspin=4` 只有一个 `_0` 通道（ARES
  `spin_channels` 映射）。
