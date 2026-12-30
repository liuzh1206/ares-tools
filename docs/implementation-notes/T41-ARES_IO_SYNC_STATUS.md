# T41-ARES_IO_SYNC 状态

- 任务分支：`feat/ares-io-sync`
- 基线分支/提交：`main` / `eb753f9`（0.4.2）
- ARES 基线：`ARES2026@feef85f2f`（2026-12-29）
- 来源设计：[T41-ARES_IO_SYNC](../architecture/T41_ARES_IO_SYNC.md)
- 当前阶段：已完成（R1–R3）
- 首个未完成阶段：无
- 设计联读：[总体设计](../architecture/ARES_TOOLS_DESIGN.md)、
  [软件架构](../architecture/SOFTWARE_ARCHITECTURE.md)、
  [T23](../architecture/T23_PAO_PROJECTION.md)、
  [T24](../architecture/T24_PAO_PROPERTIES.md)、
  [T27](../architecture/T27_PAO_STAGE_SYNC.md)、
  [T05](../architecture/T05_EXTRACT_BANDS.md)

## 范围

- ARES2026 `d9745854e..feef85f2f` 对 ares-tools 产生输入/输出影响的部分：
  - 删除 `[pao] pao_mode`/`PAOMOD`、`pao_output`/`PAOOUT`；
  - PAO 由入口决定组装/文件阶段，`[PAO]` 出现即触发组装；
  - 新增 `fft_y_ranks`/`fft_groups`/`fft_split_2d`；
  - `control.read_restart`/`read_rho`/`read_wfc` 和 PAO 路径按输入目录解析；
  - `.dat` 统一空白格式、`# node` 无 tab、manifest 列头 tab；
  - `<prefix>.input.toml`、`<prefix>.pao.log`、`<prefix>.pao.json` 产物；
  - 报告新增可选 `g_parallel`、`artifact_digests` 字段。
- 当前生成的完整输入仍由 ARES2026 接受；不改为最小/分层输入。

## 非目标

- 最小/分层 PAO 输入与快照合并；
- FFT 拓扑/带数布局的完整校验；
- 其他电子任务的 `--attach-pao`；
- 新的 PAO 结果 kind、`.pao.json`/`.pao.log` 内容解析；
- ARES/`ares-pao` 执行、DFT 计算和 ARES-EPC 变更；
- 改变 `ares-tools` 自己 `.dat` 导出的格式。

## 阶段

| 阶段 | 交付物 | 前置 | 退出条件 | 状态 |
| --- | --- | --- | --- | --- |
| R0 | 三份任务记录、T41 设计、索引/任务表 | 基线冻结 | 范围、决策和验收明确，工作分支仅文档 | 已完成 |
| R1 | 输入词表/PAO 阶段/FFT/路径同步，测试与 docs | R0 | 输入生成无已删除键；新字段、来源校验、路径重定位通过 | 已完成 |
| R2 | 新输出文本兼容、产物分类/前缀扫描，测试 | R1 | 新旧格式读取和产物发现通过 | 已完成 |
| R3 | 用户指南/设计/发布说明同步，全量验证 | R2 | 文档与代码一致，pytest/ruff 全绿 | 已完成 |

## 已冻结约定

- 旧来源中的 `pao_mode`/`pao_output` 在生成路径中明确报错，不静默转换。
- 空 `[PAO]` 保留并写出，用于触发 ARES 默认组装。
- `pao properties --from` 接受 `calculation = "pao"` 或带 `[PAO]` 组装表的电子输入；
  来源不得含 files 工作；输出不写模式键。
- `pao_bands` 的输出输入若缺少 line k 点，在生成阶段报错。
- `.pao.pdos.columns.tsv` 接受任意空白列头；`.dat` 固定宽度不需要改变数值解析器。
- 报告新增可选字段忽略；不把 `.pao.log` 作为科学数据读取。

## 验证结果

- `pytest -q`：1018 passed。
- `ruff check .`、`ruff format --check .`：通过。
- 覆盖：PAO 模式/输出键移除、FFT 字段、`read_*`/PAO 路径重定位、PAO 入口来源、
  旧键拒绝、`pao_bands` line k 点检查、新旧 bands node、tab manifest、新产物分类和前缀扫描。

## 恢复入口

本任务 R1–R3 已完成；后续最小/分层 PAO 输入和 FFT 拓扑校验如有需要，另立任务。
