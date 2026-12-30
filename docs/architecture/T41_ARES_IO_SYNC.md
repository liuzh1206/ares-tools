# T41-ARES_IO_SYNC 设计

- 状态：已完成（R1–R3）
- 任务：`T41-ARES_IO_SYNC`
- 分支：`feat/ares-io-sync`
- 基线：`main@eb753f9`（0.4.2）
- ARES 基线：`ARES2026@feef85f2f`（2026-12-29）
- ARES-EPC 基线：`7907333`，本次无变更
- 依据：[总体设计](ARES_TOOLS_DESIGN.md)、[软件架构](SOFTWARE_ARCHITECTURE.md)、
  [T23-PAO_PROJECTION](T23_PAO_PROJECTION.md)、[T24-PAO_PROPERTIES](T24_PAO_PROPERTIES.md)、
  [T27-PAO_STAGE_SYNC](T27_PAO_STAGE_SYNC.md)、[T05-EXTRACT_BANDS](T05_EXTRACT_BANDS.md)
- 依赖：`T05-EXTRACT_BANDS`、`T23-PAO_PROJECTION`、`T24-PAO_PROPERTIES`、
  `T27-PAO_STAGE_SYNC`、`T37-EXTENDED_POSTPROCESS`、`T39-PAO_PLOTS`

## 1. 目标

把 ares-tools 同步到 ARES2026 当前输入输出契约，重点覆盖 ARES2026 在
`d9745854e..feef85f2f` 之间改变的 PAO 输入阶段、FFT 并行输入、路径解析和结果文本格式。
本任务不运行 ARES 或 `ares-pao`，也不新增计算能力。

## 2. 输入契约

### 2.1 删除 PAO 模式与输出子目录

- ARES2026 已删除 `[pao] pao_mode`/`PAOMOD` 和 `pao_output`/`PAOOUT`；旧输入会被 ARES
  当作未知字段拒绝。
- ares-tools 从词表、字段注释、CLI `--pao-output`、PAO 选项表、阶段校验和生成逻辑中删除
  这两个键；当前 PAO 阶段由入口决定，所有产物写到 `control.outdir`。
- 生成器遇到包含已删除键的来源输入时直接报错并提示删除，不静默转换。
- `[PAO]` 表的“出现”本身就是 ARES 的组装触发条件；空表仍写出 `[PAO]`，不依赖任何模式键。

### 2.2 PAO 入口与阶段

| 入口 | 行为 |
| --- | --- |
| `ares scf/nscf/relax/vc-relax` + `[pao]` | 电子计算后组装 |
| `ares bands/dos/pdos/optics` + `[pao]` | 有可用源态时组装，否则提示并跳过 |
| `ares pao <input>` 或 `calculation = "pao"` | 直接用保存的电子态投影；`[pao]` 可省略 |
| `ares-pao <input>` | files 后处理；忽略 `calculation`；`[pao]` 至少含一项 files 工作 |

ares-tools 继续只提供 `pao projection`、`pao uv`、`pao properties` 和
`nscf --attach-pao` 入口，不新增其他电子任务的 `--attach-pao`。

- `projection`/`uv` 继续只生成组装输入；`validate_pao_model_intent` 删除模式字段，保留
  对 files 工作、U/V 字段的拒绝规则。
- `properties` 的 `--from` 接受可作为模型来源的输入：`calculation = "pao"` 或带有
  `[PAO]` 组装表且任务为 ARES 支持的电子计算；来源不得已经包含 files 工作，也不得含
  已删除键。生成的 `[PAO]` 不再写模式；T43 进一步把输出收敛为 `[control]`
  calculation/prefix/outdir 加 `[pao]`，需要能带路径时才写 line `[kpoints]`。
- `properties` 若选中 `pao_bands`，优先使用显式 `--kpoints`，其次来源输入或（最小 PAO
  来源的）`<outdir>/<prefix>.input.toml` 快照中的 `mode = "line"` 的 `[kpoints]`；都没有
  则报错，因为 ARES2026 只沿 line 路径生成 PAO 能带。

### 2.3 FFT 并行字段

ARES2026 新增 `[parallel]` 字段：

| 大写 | 规范名 | 类型 | 默认 |
| --- | --- | --- | --- |
| `FFTYRANKS` | `fft_y_ranks` | 整数 | `1` |
| `FFTGROUPS` | `fft_groups` | 整数 | `1` |
| `FFTSPLIT2D` | `fft_split_2d` | 布尔 | `false` |

ares-tools 只把字段加入词表和布尔路径，支持读写和未知字段识别；不复制 ARES 的拓扑
布局约束校验，仍由 ARES 检查。

### 2.4 路径解析

ARES2026 把以下相对路径解析为相对输入文件目录：

- `control.read_restart`、`read_rho`、`read_wfc` 的显式路径（保留 `auto`/`optional`
  非路径字面量）；
- `[pao]` 的全部路径字段，包括 `pao_basispath`、`pao_pbands`、`pao_topology_path`、
  `pao_berry_track_path`、`pao_atomic_proj`、`pao_wavefunction`、`pao_scattering`、
  `pao_eacbn0_pairs`、`pao_acbn0_restart_dir`。

因此派生/性质生成时，路径保护集合和重定位逻辑必须覆盖这些字段。

## 3. 输出契约

- ARES2026 `# node` 行改为空格分隔：`# node 1 G`；空标签写成 `# node 5`。旧文件的
  tab 形式仍保留兼容读取。
- `.pao.pdos.columns.tsv` 的列头仍由 ARES 用 tab 写出：
  `# column\tspin\t...`。读取器必须接受空白分隔，而不是只接受 `# column `。
- `.dat` 数值行改为无 tab、固定 24 字符宽的右对齐列；ares-tools 的数值读取按空白切分，
  列名、schema 和行解析不需要改变。`ares-tools` 自己的导出 `.dat` 不是 ARES 写点，格式
  保持现有数据集注释布局。
- 新增识别 `<prefix>.input.toml`（输入快照）、`<prefix>.pao.log` 和 `<prefix>.pao.json`
  产物类型，并修复 outdir 扫描把 `prefix.pao.json`/`prefix.pao.log` 误识别成
  `prefix.pao` 前缀的问题。
- ARES 报告仍是 schema 1；新增的 `g_parallel`、`artifact_digests` 是可选字段，不参与
  当前 ares-tools 的读取或校验。

## 4. 非目标

- 不实现最小/分层 PAO 输入与 `<prefix>.input.toml` 合并；ares-tools 继续生成完整输入，
  该完整输入在 ARES2026 中仍可运行。
- 不复制 `fft_*`、`[parallel]` 的完整拓扑/带宽校验。
- 不新增其他电子任务的 `--attach-pao`；不扩展 PAO 结果 kinds。
- 不改变 `ares-tools` 自己 `.dat` 导出的格式；不读取 `.log` 获取科学数据。
- 不解析 `.pao.json`/`.pao.log` 的模型或日志内容。
- 不运行 ARES、`ares-pao` 或 EPC；不改变 ARES-EPC 输入/输出。

## 5. 验收

1. 生成输入、Python 输入 API 和 CLI 不再出现 `PAOMOD`/`pao_mode`/`PAOOUT`/`pao_output`。
2. `nscf --attach-pao` 无其他 PAO 选项时写出 `[PAO]` 空表，不写模式。
3. 词表支持三个 FFT 字段，`fft_split_2d` 按布尔路径规范化。
4. 派生和性质生成能重定位新增的 `read_*` 路径并保留 PAO 路径保护。
5. 旧 PAO 输入来源被明确拒绝；`properties` 从当前组装输入生成无模式的 files 输入；
   `pao_bands` 的来源缺少 line 路径时明确报错。
6. 新格式 `# node 1 G`/`# node 5`、旧 tab node 和 tab manifest 均可读取。
7. `.input.toml`、`.pao.log`、`.pao.json` 的产物分类和 outdir 前缀扫描正确。
8. 用户指南、设计、任务记录与代码一致；全量 pytest、ruff check、ruff format --check 通过。
