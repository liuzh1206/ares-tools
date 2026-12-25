# T40-FRAMEWORK_REFRESH 功能审计

- 状态：已完成
- 任务：`T40-FRAMEWORK_REFRESH`
- 基线：EPC/PAO 补齐后的 966 项测试
- 对照：README、`docs/guides/USAGE.md`、TASKS、T37/T38/T39、CLI `--help`、菜单树

## 1. 结果后处理覆盖

| 结果体系 | 提取 | 绘图 | 审计结论 |
| --- | --- | --- | --- |
| 原生 ARES bands | `bands extract` / `pao` 不适用 | `bands plot` | 覆盖 |
| 原生 ARES DOS/PDOS | `dos extract` | `dos plot` | 覆盖 |
| 原生 ARES optics | `optics extract` | `optics plot` | 覆盖 |
| ARES-PAO | 24 个注册类型 | 23 个可绘图类型，另加输入配置驱动的 `cond`/`linresp` | 已覆盖 |
| ARES-EPC | 14 个注册类型 | 14 个类型 | 已覆盖 |

PAO 24 个注册类型中，`pdos-manifest` 是元数据，按设计不绘图。其余 23 个类型均由
`plotting/pao.py` 处理；`cond`/`linresp` 从输入配置推导参数集合，`--component`/
`--spin`/`--label` 只做过滤，`--file` 保留为单表覆盖入口。

EPC 14 个注册类型全部可绘图；`status` 等字符串列在 `.dat` 中保留，`phonon_dos_projected`
保留元素/原子投影列。

## 2. 菜单与 CLI 对照

- 一级菜单 1–13 的文案已与 README/USAGE、T20/T37 同步；`NSCF / PAO input generation`
  内含固定势输入和 `PAO input generation (ares-pao)`；PAO 结果位于 DOS 下面；
  `ARES-EPC results` 只含 EPC 结果。
- 菜单和 CLI 共用 `PAO_KIND_ARTIFACTS`、`PAO_PLOT_KINDS`、`PAO_ALL_PLOT_KINDS` 和
  `EPC_KIND_ARTIFACTS`/`EPC_PLOT_KINDS`，不再各自维护 kind 列表。
- 已知菜单限制：PAO 的 `--column`、`--temperature`、`--mu`、`--spin`、`--label`
  目前只在 CLI 提供；菜单 PAO plot 使用各 kind 的默认列/默认集。`Component`/`Part`
  仍通过表单提供。
- `pao plot --kind` 的 `cond`/`linresp` 从输入配置推导输出文件；配置缺相应开关时会明确
  报错，不会退回模糊目录搜索。

## 3. 文档和结构

- T20 的旧一级菜单顺序、T37 的“PAO 第一阶段只画 bands/dos/eps”、
  T37/T38 的旧菜单标签均已修正。
- `cli/main.py` 拆为入口、`parser.py`、`options.py` 和 `commands/`；`cli/menu/` 拆为
  engine/state/validators/actions/tree 等模块，原测试依赖的符号通过兼容导出保留。

## 4. 后续建议

以下不属于本轮实现范围，留作后续任务：

1. 在菜单 PAO plot 表单暴露 `Column`、`Temperature`、`Mu`、`Spin`、`Label` 字段。
2. 如需支持 `nspin = 4`/非共线 PAO 电导的 spin 通道集合，再按 ARES 实际输出修正
   `cond` 的 spin 推导。
