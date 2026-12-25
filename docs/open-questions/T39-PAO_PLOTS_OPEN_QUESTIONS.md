# T39-PAO_PLOTS 待确认项

- 状态：已决定（R0）
- 依据：[T39_PAO_PLOTS](../architecture/T39_PAO_PLOTS.md)

## 已决定

- PAO 使用独立的 `plotting/pao.py`；`plotting/optics.py` 只保留原生 ARES 光学。
- 按表头家族分派；不把多轴表猜成一个通用曲线。
- `pdos-manifest` 只提取，不绘图。
- 不新增运行时依赖，不运行 `ares-pao`。
- 计划覆盖当前所有已注册 PAO 结果种类；`cond_*`/`linresp.*` 单独处理。

## 待实现时确认

- 多轴表的默认图型（热图/切片）和精确列名在实现前以色头冻结。
