# T42-INPUT_DRIVEN_MENUS 设计

- 状态：已完成（R1–R5）
- 任务：`T42-INPUT_DRIVEN_MENUS`
- 分支：`feat/input-driven-menus`
- 基线：`feat/ares-io-sync@28fafdf`（含 T41；`main@eb753f9` 为 0.4.2）
- ARES 基线：`ARES2026@feef85f2f`
- ARES-EPC 基线：`7907333`
- 依据：[总体设计](ARES_TOOLS_DESIGN.md)、[软件架构](SOFTWARE_ARCHITECTURE.md)、
  [T37-EXTENDED_POSTPROCESS](T37_EXTENDED_POSTPROCESS.md)、
  [T39-PAO_PLOTS](T39_PAO_PLOTS.md)、[T41-ARES_IO_SYNC](T41_ARES_IO_SYNC.md)
- 依赖：`T05-EXTRACT_BANDS`、`T06-EXTRACT_DOS`、`T23-PAO_PROJECTION`、
  `T24-PAO_PROPERTIES`、`T25-NSCF_INPUT`、`T26-PYTHON_INPUT_API`、`T37`、`T39`、`T41`
- 范围：菜单读取 ARES/ARES-EPC 输入后的计算状态解析、按输入提供的功能限制后处理选择、
  数字多选、结果菜单的多结果执行，以及输入生成表单的源状态回填
- 非目标：运行 ARES/ARES-EPC、增加新的结果数据模型或结果 kind、最小 `ares-pao` 输入
  生成（由 T43 处理）、ARES 完整科学校验、从 `.log` 读取科学数据

## 1. 目标

用户在菜单中提供输入文件后，工具应像 ARES 一样读取它，并把这次计算实际需要的状态带入
后续操作：

1. **后处理**：根据输入配置中打开的功能，只列出受支持且确实会产出的结果 kind；PAO 和
   EPC 可以一次选择多个 kind，数字选择支持 `1,2`、`1-3` 和空格/逗号混用。
2. **输入生成**：从源输入读取计算状态，回填菜单中可编辑的设置；未显示的源设置继续由
   CLI/后端保留，不被菜单丢弃。
3. **PAO 最小输入读取**：按 ARES2026 的分层规则，最小 PAO 输入只带 `[control]`
   `prefix`/`outdir`、`[pao]` 和（需要时）`[kpoints]`；其余来自
   `<outdir>/<prefix>.input.toml` 快照。菜单解析这类输入时读取同一有效状态。

## 2. 输入状态解析

新增 `src/ares_tools/ares/input_state.py`，提供只读 `AresInputState` 和加载函数。状态至少
包含：

| 字段 | 来源 | 用途 |
| --- | --- | --- |
| `path` | 输入文件路径 | 路径重定位、快照定位、诊断 |
| `document` | `ares.config.load` | 原始规范化文档 |
| `calculation` / `calculation_present` | `control.calculation`（缺省 `scf`） | 区分普通 ARES 输入与最小 PAO 输入 |
| `prefix` / `outdir` / `outdir_path` | `control.*` | 结果定位、生成输入的最小控制块 |
| `kpoints` | `[kpoints]` | PAO bands line 判定、菜单摘要 |
| `nbnd` | `system.nbnd` | NSCF/PAO 表单回填 |
| `nspin` / `lspinorb` | `system.*` | 菜单摘要、自旋相关提示 |
| `output` | `[output]` | save_bands/save_eigen/save_dos/save_proj/save_optics |
| `pao` | `[pao]` | PAO 功能与模型设置 |
| `minimal_pao` | 有 `prefix`/`outdir` 且无 `structure`/`species` | 决定是否按快照分层 |
| `snapshot_path` | `<outdir>/<prefix>.input.toml` | 最小 PAO 输入的有效状态来源 |

- 输入缺失时，菜单保持原有手工行为；输入存在但无法解析时，菜单显示错误，不使用半解析
  状态。执行仍走 CLI，由 CLI 给出相同错误并保留表单设置。
- 菜单只回填可编辑字段；源输入中的 `structure`、`species`、`system` 等未显示设置由现有
  生成器复制/继承，不新造菜单字段。
- `AresInputState` 不负责结果文件发现、结果解析或绘图；它只解析输入。

### 2.1 PAO 最小输入的有效状态

按 ARES2026 `crates/ares-io/src/pao_input.rs`：

1. `[control]` 含 `prefix`、`outdir`、且无 `structure`、无 `species` 的输入按快照分层；
2. `[control]`、`[pao]`、`[output]` 总会读取；`[kpoints]` 仅在 `pao_bands` 需要能带路径
   时读取；
3. `[pao]` 与（需要时的）`[kpoints]` 替换快照同名表；其他表按键覆盖快照；
4. 快照存在时按上述规则合并；快照缺失时使用输入自身状态，执行时由 ARES/CLI 报告快照
   错误。快照存在但无效时，菜单显示解析错误，不使用半解析状态。

有效状态用于 PAO 结果可用性（尤其 `[output]` 缺省时从快照读取 save 开关）和
`pao_bands` 的 line 路径判定。普通完整输入仍直接按自身文档解析。

### 2.2 EPC 输入状态

读取 ARES-EPC `key = value` 控制输入，提取 `calcType`、`calcMethod`、`calcRun`、
`calcPhononThermal`、`calcPhononDos`、`calcPhononSpectrum`、`calcElphLambda`、
`calcElphAlpha2F`、`calcElphPhononSelfEnergy`、`calcElphElectronSelfEnergy` 和
`scEliashbergTcSearch`。这些值用于后处理 kind 可用性和菜单摘要；菜单不复制 ARES-EPC 的
完整校验。

## 3. 结果可用性

新增 `src/ares_tools/ares/postprocess.py`，只返回受支持的 kind 名称。ARES/PAO/EPC 的输出
策略按 ARES2026、ARES-EPC 当前实现镜像；仅用于“哪些后处理可能适用”，不替代 ARES 实际
运行校验。

### 3.1 ARES 原生结果

沿用 ARES `OutputConfig::resolve` 的任务连接和默认值：

- `control.disk_io = "none"` 时不产生产物；
- `eigen`：`save_eigen`（缺省 true，`md`/`optics` 不连接）；
- `bands`：`save_bands`（缺省仅 `bands`，连接 `bands`/`nscf`）；
- `total` DOS：`save_dos`（缺省 `dos`/`pdos`，连接 `dos`/`pdos`/`nscf`）；
- `pdos`：仅 `dos`/`pdos` 任务；`save_proj` 缺省 true、连接 `dos`/`pdos`。
  `bands` 任务的 `save_proj` 写 `.bands.proj.dat`（投影能带），不是 `.pdos.dat`，
  当前不作为结果 kind 提供；`nscf` 不连接 `save_proj`；
- `optics`：`save_optics`（缺省且仅连接 `optics`）。

显式 `true` 但未连接的任务不视为可用结果；`false` 一律关闭。菜单族为 `bands`
（`bands`/`eigen`）、`dos`（`total`/`pdos`）、`optics`（`optics`）。

### 3.2 PAO 结果

PAO 文件任务由 `[pao]` 和对应输出开关判定：

| 输入 | 结果 kind |
| --- | --- |
| `pao_bands` 且有效 `[kpoints] mode = "line"` | `bands`（`save_bands`）、`bands-eigen`（`save_eigen`） |
| `pao_dos` | `dos`（`save_dos`）、`pdos`/`pdos-manifest`（`save_proj`） |
| `pao_optics` | `eps`、`sigma`、`derived`、`jdos` |
| `pao_optics` 且 `pao_emissivity` | `emissivity`、`emist` |
| `pao_transport` | `transport` |
| `pao_kappa`/`pao_hall`/`pao_mobility` 任一 | `sigma-dc` |
| `pao_hall` | `hall`、`nernst` |
| `pao_mobility` | `mobility` |
| `pao_conductivity` | `cond`（参数化，仅绘图） |
| `pao_band_occ` | `bocc` |
| `pao_pbands` 有值 | `pbands` |
| `pao_topology` 且模式 `berry`/`chern`/`wilson`/`weyl` | 同名结果 |
| `pao_topology` 且模式 `linear_response` | `linresp`（参数化，仅绘图） |
| `pao_topology` 且模式为 `spin_hall`/`orbital_hall`/`anomalous_hall`、`pao_response_do_ac = true` | `hall-ac` |
| `pao_topology` 且模式 `berry_phase`、`pao_resta = true` | `polarization` |

- `pdos-manifest` 只提取；`cond`/`linresp` 只绘图；菜单按动作过滤。
- 未在工具注册的结果（如 ARES 其余 response 表、`pao_effective_mass`、`pao_ipr`、
  `pao_density`、`pao_z2pack` 等）不列入后处理选项。
- 最小 PAO 输入按 2.1 的快照有效状态判定 `[output]` 和 `[kpoints]`。

### 3.3 EPC 结果

按 ARES-EPC 的 `calcType`/`calcRun`/功能开关/方法判定：

- `phonon`/`elph` 只有 `calcRun = "postprocess"` 时才产出属性结果；
- `phonon`：`calcPhononSpectrum` → `phonon-spectrum`、`phonon-spectrum-connected`；
  `calcPhononDos` → `phonon-dos`、`phonon-dos-projected`；
  `calcPhononThermal` → `phonon-thermal`；
- `elph`：`calcElphLambda` → `total-lambda`、`mode-coupling`；
  `calcElphPhononSelfEnergy` → `mode-coupling`；
  `calcElphAlpha2F` → `alpha2f`；`calcElphElectronSelfEnergy` → `electron-self-energy`；
- `superconductor`：`MAD` → `sc-mad`；`McMillan` → `sc-mcmillan`；`Eliashberg` →
  `sc-eliashberg`、`sc-eliashberg-gap`，`scEliashbergTcSearch` 缺省 true 时另有
  `sc-eliashberg-search`。
- 其他输入值或未识别的功能组合不列出结果。

## 4. 菜单行为

### 4.1 结果菜单

- `Config file`/`EPC input file` 有效时，解析状态并只列出可用 kind。
- 可用 kind 以编号列表显示；输入支持 `1,2`、`1-3`、空格或逗号混用，也接受完整 kind
  名或唯一前缀。数字按当前显示列表编号。
- 有效输入时默认全选所有可用 kind；没有输入或输入不可解析时保持旧默认：PAO `bands`、
  EPC `phonon-spectrum`、DOS `total`、optics 唯一 kind；bands 无输入时保持自动
  （先 `bands` 再 `eigen`）。
- 输入可用 kind 为空时，菜单显示错误并阻止提交；显式 `--file` 仍按文件兜底，不因输入
  过滤而丢失。
- 多 kind 时 `--file` 只允许一个 kind；选择多个 kind 时输出按 CLI 多结果规则处理。
- 结果菜单保留现有 `Prefix` 自动识别和草稿；配置/目录变化重置为新的可用 kind，未变化时
  保留用户选择。
- 结果菜单选定 ARES/PAO 输入配置后，若 `Directory` 尚未手动编辑，自动跟到输入配置解析出
  的 outdir（含最小 PAO 输入的 `[control] outdir`）；手动编辑过 `Directory` 则保留用户值。
  EPC 输入文件只用于推导可用 kind，不改变 EPC 结果目录。
- 菜单顶部显示已解析的输入状态摘要（计算类型、prefix/outdir、kpoints、nspin/nbnd 等；
  EPC 另显示 calcType/calcRun/功能），PAO/EPC 可用 kind 由 `Result kinds` 字段列出；
  自动读取值在手动编辑前保持默认色。
- 顶部 `Prefix override`/`Outdir override` 是显式覆盖字段（未设置时为 `-`）；输入解析出
  的 prefix/outdir 在 `Input` 摘要行显示。PAO plot 只显示所选 kind 相关的选择器。
  其中 `eps`/`sigma` 还显示 `Y scale`，选择 `symlog` 后再显示 `Symlog linthresh`。

### 4.2 输入生成表单

- `NSCF`：继续从源回填 kpoints/NBND；源含 `[pao]` 时回填 PAO 设置，源含 `[optics]` 时
  回填光学设置；未手动编辑的字段才回填。
- `PAO projection`/`UV`：从源 `[pao]` 回填可编辑的基组、阈值、shift、nspinor、interp、
  ACBN0/eACBN0 和 NBND 设置；未显示设置继续由生成器保留/合并。
- `PAO properties`：显示源计算状态、kpoints 和 PAO 模型设置；property 任务与参数仍需用户
  选择/设置，不从源推断。
- `ARES-EPC input`：显示源 ARES 输入状态摘要；`structFile` 和网格仍由用户设置。
- 失败时保留表单设置并返回同一表单。

## 5. CLI 与输出

- `--kind` 对 bands/DOS/PAO/EPC 的 extract/plot 可重复；同一命令内去重保序。
- 单 kind 保持既有行为：提取默认 stdout（`.dat`/bands/DOS 的既有默认文件规则不变），
  绘图保持既有默认文件名。
- 多 kind：`-o` 表示输出目录，省略时写当前目录；每 kind 一个文件。图片按 kind 使用稳定
  默认名；提取按结果族使用：bands 为 `<prefix>.arestools.band|eigen.<format>`，DOS 为
  `<prefix>.arestools.dos|pdos.<format>`，PAO 为
  `<prefix>.arestools.pao_<kind>.<format>`，EPC 为 `epc_<kind>.<format>`。`.dat` 的
  自旋拆分沿用旧规则。
- `--file` 与多 kind 冲突时报用法错误。
- PAO extract/plot 未给 `--kind` 且无 `--file` 时，如果有效输入存在，按可用 kind 执行；
  否则保持旧的 `--kind` 必填错误。
- EPC extract/plot 新增 `--config`（ARES-EPC 输入）；未给 `--kind` 且无 `--file` 时从该
  输入推导 kind；仍不给输入时保持旧用法错误。
- bands/DOS/optics 的省略 kind 默认行为不变。

## 6. 主要文件

- 新增 `src/ares_tools/ares/input_state.py`：输入状态与快照有效视图。
- 新增 `src/ares_tools/ares/postprocess.py`：结果 kind 可用性。
- `src/ares_tools/ares/epc.py`：EPC 输入状态辅助（如需要）。
- `src/ares_tools/cli/parser.py`、`cli/commands/results.py`：多 kind 与 EPC `--config`。
- `src/ares_tools/cli/menu/actions_results.py`、`actions_nscf.py`、`actions_pao.py`、
  `actions_epc.py`、`state.py`、`engine.py`：状态读取、回填、数字多选和表单。
- `tests/test_input_state.py`、`tests/test_result_availability.py`、
  `tests/test_results_cli.py`、`tests/test_result_menu.py`、相关生成菜单测试。
- 指南与任务文档：`docs/guides/USAGE.md`、`docs/architecture/T37_EXTENDED_POSTPROCESS.md`、
  `docs/architecture/T39_PAO_PLOTS.md`、`README.md`、`PYPI_README.md`、
  `docs/guides/RELEASE_AND_COMPATIBILITY.md`。

## 7. 验收

- 输入状态解析覆盖计算类型、prefix/outdir、kpoints、nbnd、nspin、output、pao 和快照
  分层；无效输入不会生成半解析状态。
- 原生、PAO、EPC 可用性表与 ARES/ARES-EPC 当前规则一致；未支持的结果不出现。
- 菜单只列可用 kind，数字多选支持 `1,2`、`1-3`；默认、重置、空集和文件兜底符合 4.1。
- ARES/PAO 结果表单选定输入后，未手动编辑的目录跟随输入 outdir；手动目录和 EPC 结果
  目录不被输入文件覆盖。
- PAO `eps`/`sigma` 的菜单选择器显示 `Y scale` 及 `symlog` 时的 `Symlog linthresh`，
  选择结果传入 `pao plot`。
- 生成表单从源回填可编辑字段，未显示源设置不丢失；失败保留草稿。
- 单 kind 回归通过；多 kind CLI 输出命名、目录、`--force`、`--file` 冲突有测试。
- `pytest`、`ruff check .`、`ruff format --check .` 全绿，文档与实现一致。
