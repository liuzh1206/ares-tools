# T37-EXTENDED_POSTPROCESS 实现状态

- 状态：已完成
- 任务：`T37-EXTENDED_POSTPROCESS`
- 设计：[T37_EXTENDED_POSTPROCESS](../architecture/T37_EXTENDED_POSTPROCESS.md)

## 当前结果

- 已完成原生 ARES 光学、`ares-pao` 文本结果和 ARES-EPC 文本/YAML 结果的共同设计，
  包括能力拆分、输入定位、导出、绘图边界和推迟项。
- R1 已实现原生 `.optics.dat` 的解析、导出和 `optics extract/plot`；使用 T36 的共享
  定位和 `--file`。
- R2 已实现 `ares-pao` 文本结果的通用表解析、`pao extract`；`pao` 顶层命令保留原有
  projection/uv/properties 输入子命令。PAO 的类型化绘图由 T39 完成，覆盖 23 个注册类型
  和 `cond`/`linresp` 文件入口。
- R3 已实现 ARES-EPC 的文本 frontmatter 和 YAML 解析、`epc extract`，以及 phonon
  spectrum/DOS（含 connected/projected）、thermal、alpha2F、total-lambda、
  mode-coupling、electron-self-energy 和超导 Tc/search/gap 的 `epc plot`。使用固定
  文件名定位，不读取 HDF5。`status` 列在 `.dat` 中按字符串保留。
- R4 菜单入口已实现：PAO 结果处理是 `PAO results extraction / plotting` 一级入口，
  放在 DOS 处理下面；PAO 输入生成在 `NSCF / PAO input generation` 内。Optics 与 Bands/DOS
  并列放在顶层；EPC 结果保留在 `ARES-EPC results`。三类结果都提供状态化提取和绘图表单。
- ARES-EPC `sc_tc` 结果随 T44-EPC_V1_SYNC 同步：`sc_mad_tc.yaml`/`sc_mcmillan_tc.yaml`
  按 `method` 识别为 `sc-mad`/`sc-mcmillan`，旧 `sc_mad_tc`/`sc_mcmillan_tc` artifact
  不再兼容；见 [T44-EPC_V1_SYNC](../architecture/T44_EPC_V1_SYNC.md)。

## 阶段

| 阶段 | 范围 | 状态 |
| --- | --- | --- |
| R0 | 设计、能力拆分、测试计划和边界 | 已完成 |
| R1 | 原生光学 `.optics.dat`：解析、导出、`optics extract/plot` | 已完成 |
| R2 | `ares-pao` 文本结果：解析、导出；T39 补齐类型化绘图 | 已完成 |
| R3 | ARES-EPC 文本/YAML：解析、导出和绘图 | 已完成 |
| R4 | 菜单入口、PAO/EPC 类型化绘图和可选扩展 | 已完成 |

## 边界

- R1 已接替原 `T07-EXTRACT_OPTICS` 和 `T08-PLOTTING` 中跳过的光学部分；既有能带/DOS
  命令和行为不变。
- PAO 只读文本结果，不读模型/基组表；EPC 只读文本/YAML，不读 HDF5；不运行任何计算
  程序。
- 输入定位复用 `resolve_data_source`，不另建搜索逻辑；`--file` 是显式兜底。
- 不增加运行时依赖，不新增 `.dat`/`--wide` 输出，不改现有菜单编号。
