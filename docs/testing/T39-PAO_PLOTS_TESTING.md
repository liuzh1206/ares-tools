# T39-PAO_PLOTS 测试记录

- 状态：已完成
- 任务：`T39-PAO_PLOTS`
- 设计：[T39_PAO_PLOTS](../architecture/T39_PAO_PLOTS.md)

## 计划验收

| 编号 | 场景 | 证据 | 结果 |
| --- | --- | --- | --- |
| T39-A01 | PAO 独立绘图模块和现有四类回归 | `test_pao_plot_bands`、`test_pao_plot_bands_eigen`、`test_pao_plot_dos_and_eps`、`test_plot_kinds_cover_all_registered_results` | 通过 |
| T39-A02 | PDOS、投影带、带-轨道占据 | `test_pao_plot_each_result_kind[pdos/pbands/bocc]` | 通过 |
| T39-A03 | 光谱类 | `test_pao_plot_each_result_kind[sigma/derived/jdos/emissivity/emist]` | 通过 |
| T39-A04 | 输运类 | `test_pao_plot_each_result_kind[transport/sigma-dc/hall/nernst/mobility]`、`test_pao_plot_grid_slice` | 通过 |
| T39-A05 | 拓扑/响应类 | `test_pao_plot_each_result_kind[berry/chern/wilson/weyl/hall-ac/polarization]` | 通过 |
| T39-A06 | 参数化表 | `test_parameterized_targets_follow_input_configuration`、`test_cond_targets_use_ares_spin_index`、`test_pao_plot_parameterized_kind_uses_input_configuration`、`test_pao_plot_detects_parameterized_file` | 通过 |
| T39-A07 | 菜单选择器 | `test_menu_pao_plot_form_carries_selectors` | 通过 |

## 夹具来源

- `eps`、`dos`、`pdos`、`transport` 沿用原有真实 ARES-PAO 夹具。
- 其余 PAO 结果使用紧凑 schema 夹具，列名和表头来自 ARES2026 的
  `crates/ares-pao/src/pao/output/` 写出器；这些夹具不是计算运行结果，只用于绘图
  分派和坐标轴 smoke test。
- 全量验证：`984 passed`，`ruff check .` 和 `ruff format --check .` 通过。
