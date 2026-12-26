# T40-FRAMEWORK_REFRESH 功能审计

- 状态：已完成
- 任务：`T40-FRAMEWORK_REFRESH`
- 基线：菜单展开/字段补齐/Origin `.dat` 导出/EpcInput API/功能默认值后的 984 项测试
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
  直接含固定势输入和三个 PAO 输入动作；PAO 结果位于 DOS 下面；
  `ARES-EPC results` 只含 EPC 结果；`ARES-EPC input generation` 与 SCF/NSCF 输入一起放在
  顶层第 3 项，Help/Version 保持最后。
- 菜单和 CLI 共用 `PAO_KIND_ARTIFACTS`、`PAO_PLOT_KINDS`、`PAO_ALL_PLOT_KINDS` 和
  `EPC_KIND_ARTIFACTS`/`EPC_PLOT_KINDS`，不再各自维护 kind 列表。
- 菜单 PAO plot 已提供 `Column`、`Temperature`、`Mu`、`Spin`、`Label` 字段；与 CLI 的
  `--component`/`--part` 一起组成完整选择集合。
- `pao plot --kind` 的 `cond`/`linresp` 从输入配置推导输出文件；配置缺相应开关时会明确
  报错，不会退回模糊目录搜索。

## 3. 文档和结构

- T20 的旧一级菜单顺序、T37 的“PAO 第一阶段只画 bands/dos/eps”、
  T37/T38 的旧菜单标签均已修正。
- `cli/main.py` 拆为入口、`parser.py`、`options.py` 和 `commands/`；`cli/menu/` 拆为
  engine/state/validators/actions/tree 等模块，原测试依赖的符号通过兼容导出保留。
- 输入生成的功能默认值规则已写入总体设计、软件架构、`AGENTS.md` 和 `DEVELOPMENT.md`；
  PAO 性质默认值与 EPC 功能/方法默认值都按“显式值优先、只补缺失基础参数”执行。
- 生成输入的字段注释规则已统一：ARES TOML 使用行内注释，ARES-EPC 生成器使用行内字段注释，注释表
  集中在 `ares/input_comments.py`；PAO/EPC 生成路径均使用带注释渲染，枚举字段的注释给出
  数值码含义，`tests/test_input_comments.py` 覆盖键覆盖率和枚举码说明。
- PAO 投影/U/V 已补常用默认参数：投影基组/阈值/shift/spinor，ACBN0/eACBN0 的迭代上限、
  容差和 mixing；性质阶段继续按 `PAO_PROPERTY_DEFAULTS` 补所选任务默认值。

## 4. 后续建议

PAO `cond` 的 spin 使用 ARES 的 0 基文件名后缀：`nspin = 2` 生成 `_0`/`_1`，
`nspin = 1/4` 生成单个 `_0`。该规则由 ARES2026
`crates/ares-cli/src/commands/pao.rs::spin_channels` 和
`crates/ares-pao/src/pao/optics/driver.rs` 的 spin 循环核实。

当前无未决功能缺口。
