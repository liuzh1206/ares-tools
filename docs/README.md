# 文档索引

本目录保存项目设计、任务记录和 AI 开发流程。开始新任务时先读 [AGENTS.md](../AGENTS.md)、
[DEVELOPMENT.md](../DEVELOPMENT.md) 和本文件；只有需要追溯设计或实现证据时，再进入具体文档。

## 入口

| 文档 | 用途 |
| --- | --- |
| [AGENTS.md](../AGENTS.md) | AI 协作短契约、规则和命令入口 |
| [DEVELOPMENT.md](../DEVELOPMENT.md) | 工具链、模块边界、依赖、测试与验证命令 |
| [AI 开发流程](AI_END_TO_END_WORKFLOW.md) | 分支隔离、R0、阶段交付、验收、证据和本地上下文 |
| [路线图](architecture/ROADMAP.md) | 当前状态、里程碑、任务依赖、风险和发布节奏 |
| [任务拆分](architecture/TASKS.md) | 主任务的具体子任务、目标、依赖、验收和文档位置 |
| [项目设计](architecture/ARES_TOOLS_DESIGN.md) | 输入生成、配置、k 点、结果解析、导出和绘图设计 |
| [软件架构](architecture/SOFTWARE_ARCHITECTURE.md) | 分层、模块接口、ARES 名称/数字枚举、报告与数据流 |
| [源码架构](architecture/SOURCE_ARCHITECTURE.md) | `src/ares_tools` 包布局、层间依赖和新增功能的放置规则 |
| [代码规范](guides/CODING_STANDARDS.md) | Python 官方式格式、类型、错误、I/O、测试和文档约定 |
| [项目规范](guides/PROJECT_STANDARDS.md) | 包结构、兼容性、依赖、文档、Git 和发布规则 |
| [ares.cell 结构格式](guides/ARES_CELL.md) | ARES 原生结构格式、运动标志及与 POSCAR 的差异 |
| [使用指南](guides/USAGE.md) | 安装、命令示例、输入/输出约定和当前范围 |
| [Python API](guides/PYTHON_API.md) | 用 `AresInput`/`EpcInput` 构造输入，用 `AresRun`/`ResultReader` 读取结果、导出和绘图 |
| [发布与兼容说明](guides/RELEASE_AND_COMPATIBILITY.md) | 版本状态、ARES 格式兼容、变更规则和发布检查 |
| [设计待确认项](open-questions/DESIGN_OPEN_QUESTIONS.md) | 实现前必须冻结的 OQ 跟踪 |

## 目录约定

| 目录 | 内容 | 命名 |
| --- | --- | --- |
| `docs/architecture/` | 范围和架构需求 | 设计文档及任务需求 `<TASK>.md` |
| `docs/guides/` | 用户与贡献者指南 | 按主题命名 |
| `docs/implementation-notes/` | 实施状态、阶段表和恢复入口 | `<TASK>_STATUS.md` |
| `docs/testing/` | 可复现的验证矩阵和证据 | `<TASK>_TESTING.md` |
| `docs/open-questions/` | 备选方案、决策、未决问题和影响 | `<TASK>_OPEN_QUESTIONS.md` |

`<TASK>` 使用 `Txx-NAME` 形式的任务编号，例如 `T04-INSPECT`、`T10-CONFIG_DERIVE` 或
`T13-KPOINTS_GENERATE`。一个任务
对应一组三份记录，由 AI 按 [AI 开发流程](AI_END_TO_END_WORKFLOW.md) 维护。测试夹具放在
`tests/fixtures/`，不放在 `docs/`。

## 文档职责

- README 写项目概览、安装、常用入口和文档链接。
- `docs/guides/USAGE.md` 按任务写使用步骤和常见示例，不展开内部默认值、实现步骤或测试证据。
- `docs/guides/PYTHON_API.md` 写公开 Python 接口、参数和行为。
- `docs/guides/RELEASE_AND_COMPATIBILITY.md` 写用户可见变化、兼容性和发布检查。
- `docs/architecture/` 写行为契约、默认值、算法和模块边界。
- `docs/implementation-notes/`、`docs/testing/` 和 `docs/open-questions/` 写实施状态、验证证据
  和决策记录。

## 当前状态

项目已完成 M1–M7 的主要功能：`T01-CLI_BASELINE`、`T02-VOCABULARY`、`T03-STRUCTURES`、
`T04-INSPECT`、`T05-EXTRACT_BANDS`、`T06-EXTRACT_DOS`、`T08-PLOTTING`（能带/DOS）、
`T09-CONFIG_INIT`、`T10-CONFIG_DERIVE`、`T11-CONFIG_CHECK`、`T12-CONFIG_APPLY` 和 `T13-KPOINTS_GENERATE` 已完成；
CLI 入口、ARES 输入词表、`ares.cell` 结构读取、运行报告/产物检查、结果提取、能带/DOS 绘图、
初始配置生成、NSCF/PAO 输入生成、配置检查和顶层 section 合并能力可用；`T07-EXTRACT_OPTICS` 按用户
要求跳过，光学后处理由 T37 设计接管；k 点明确模式（`gamma`/`automatic`/`spacing`/`reduced`/`explicit`/手动 `line`）
已实现；T14 的 ASE 自动 1D/2D/3D 路径也已实现。ASE 与 matplotlib 是基础依赖。总体设计已于
2026-12-24 确认，OQ-01～OQ-09 已决定；`0.5.0` 已发布到 PyPI。

`T42-INPUT_DRIVEN_MENUS` 已完成：菜单读取 ARES/ARES-EPC 输入后解析计算状态，按输入
打开的功能提供后处理，并支持数字多选和生成表单的源状态回填。设计见
[T42-INPUT_DRIVEN_MENUS](architecture/T42_INPUT_DRIVEN_MENUS.md)。

`T43-PAO_MINIMAL_INPUT` 已完成：把 `pao properties` 输出收敛为 `[control]` prefix/outdir
加 `[pao]`，仅在需要能带路径时写 line `[kpoints]`。设计见
[T43-PAO_MINIMAL_INPUT](architecture/T43_PAO_MINIMAL_INPUT.md)。

`T44-EPC_V1_SYNC` 已完成：同步 ARES-EPC v1.0.0 的输入键/默认值和 `sc_tc` 结果格式。
设计见 [T44-EPC_V1_SYNC](architecture/T44_EPC_V1_SYNC.md)，状态见
[T44-EPC_V1_SYNC_STATUS](implementation-notes/T44-EPC_V1_SYNC_STATUS.md)。

`T20-INTERACTIVE_MENU` 已完成：`arestools` 提供编号菜单；
`SCF/relax input generation`（第一项）支持状态化设置，所有编号菜单共用固定摘要区域刷新。设计见
[T20-INTERACTIVE_MENU](architecture/T20_INTERACTIVE_MENU.md)，状态见
[implementation-notes/T20-INTERACTIVE_MENU_STATUS.md](implementation-notes/T20-INTERACTIVE_MENU_STATUS.md)。

后续输入扩展已列入[任务拆分](architecture/TASKS.md)：

- `T21-LATTICE_EDIT`：已完成，含 `ares.cell` 写回、超胞、固定原子方向组合、真空层、二维
  材料 z 居中和 vc-relax 晶格约束；
- `T22-OPTICS_INPUT`：已完成，optics 直接参数/菜单输入，保留 fragment 方式；
- `T23-PAO_PROJECTION`：已完成，含 SCF/NSCF 后的 PAO 投影和 ACBN0/EACBN0 迭代求 U/V 输入；
- `T24-PAO_PROPERTIES`：已完成，含 PAO 投影/U-V/性质三阶段直接入口与独立 `ares-pao`
  性质输入；
- `T25-NSCF_INPUT`：已完成，NSCF 输入生成的独立命令、直接 k 点生成和菜单第二项；
- `T26-PYTHON_INPUT_API`：已完成，可写的 `AresInput` Python 输入对象和开发文档入口；
- `T27-PAO_STAGE_SYNC`：已完成，PAO 阶段规则与 ARES2026 当前 standalone 判定同步；
- `T28-NSCF_KPOINT_RULES`：已完成，修正 `nscf` 的 k 点模式限制；
- `T29-TOML_RENDERING`：已完成，双层数组多行化和派生配置注释；
- `T30-CONFIG_INIT_OUTPUT`：已完成，`config init` 默认按任务命名输出文件；
- `T31-NOTE_SEVERITY`：已完成，自动 k 路径说明改为 note，不改变确认默认值；
- `T32-PLOT_AXES`：已完成，能带/DOS 坐标轴和自旋布局调整；
- `T33-PLOT_WINDOW`：已完成，能带图可选能量窗口，默认全范围；
- `T34-SCALAR_FERMI`：已完成，绘图统一使用标量 Fermi 能；
- `T35-WIDE_EXPORT`：已完成，能带/DOS 宽表输出，方便直接导入 Origin；
- `T36-ARTIFACT_LOOKUP`：已完成，数据后处理和绘图统一按配置 outdir/prefix、outdir
  搜索和 `--file` 兜底定位输入；
- `T37-EXTENDED_POSTPROCESS`：R1–R3、R4 菜单入口和 PAO 绘图已完成，覆盖原生光学、
  `ares-pao` 文本结果、ARES-EPC 文本/YAML 结果；已完成；
- `T38-EPC_INPUT`：已完成，提供 `epc input` 和顶层 `ARES-EPC input generation` 菜单，
  生成 `dftCode=ares` 的 `phonon`/`elph`/`superconductor` 控制输入，并提供可写
  `EpcInput` Python API 和功能/方法默认值补齐；
- `T39-PAO_PLOTS`：已完成，为 PAO 文本结果提供独立绘图模块和按类型分派；
- `T40-FRAMEWORK_REFRESH`：已完成，处理菜单表述/文档、EPC 输入规范、
  `main`/`menu` 拆分和功能审计（[审计记录](implementation-notes/T40-FRAMEWORK_REFRESH_AUDIT.md)）；
- `T41-ARES_IO_SYNC`：已完成，对齐 ARES2026 PAO 输入阶段、FFT 并行字段、路径解析和
  新输出格式；设计见 [T41-ARES_IO_SYNC](architecture/T41_ARES_IO_SYNC.md)；

`T05-EXTRACT_BANDS` 已完成，设计见
[T05-EXTRACT_BANDS 设计](architecture/T05_EXTRACT_BANDS.md)。`T06-EXTRACT_DOS` 已完成，
设计见 [T06-EXTRACT_DOS 设计](architecture/T06_EXTRACT_DOS.md)。`T08-PLOTTING` 已完成，
设计见 [T08-PLOTTING 设计](architecture/T08_PLOTTING.md)。`T04-INSPECT` 已完成，设计见
[T04-INSPECT 设计](architecture/T04_INSPECT.md)。已完成任务的设计见
[T01-CLI_BASELINE 设计](architecture/T01_CLI_BASELINE.md)、
[T02-VOCABULARY 设计](architecture/T02_VOCABULARY.md)、
[T03-STRUCTURES 设计](architecture/T03_STRUCTURES.md)、
[T04-INSPECT 设计](architecture/T04_INSPECT.md)、
[T05-EXTRACT_BANDS 设计](architecture/T05_EXTRACT_BANDS.md)、
[T06-EXTRACT_DOS 设计](architecture/T06_EXTRACT_DOS.md) 以及
[T08-PLOTTING 设计](architecture/T08_PLOTTING.md)、
[T09-CONFIG_INIT 设计](architecture/T09_CONFIG_INIT.md)、
[T10-CONFIG_DERIVE 设计](architecture/T10_CONFIG_DERIVE.md) 以及
[T11-CONFIG_CHECK 设计](architecture/T11_CONFIG_CHECK.md)，状态、测试矩阵和开放问题见
[implementation-notes/T01-CLI_BASELINE_STATUS.md](implementation-notes/T01-CLI_BASELINE_STATUS.md)、
[testing/T01-CLI_BASELINE_TESTING.md](testing/T01-CLI_BASELINE_TESTING.md) 和
[open-questions/T01-CLI_BASELINE_OPEN_QUESTIONS.md](open-questions/T01-CLI_BASELINE_OPEN_QUESTIONS.md)，
以及
[implementation-notes/T02-VOCABULARY_STATUS.md](implementation-notes/T02-VOCABULARY_STATUS.md)、
[testing/T02-VOCABULARY_TESTING.md](testing/T02-VOCABULARY_TESTING.md) 和
[open-questions/T02-VOCABULARY_OPEN_QUESTIONS.md](open-questions/T02-VOCABULARY_OPEN_QUESTIONS.md)，
以及
[implementation-notes/T03-STRUCTURES_STATUS.md](implementation-notes/T03-STRUCTURES_STATUS.md)、
[testing/T03-STRUCTURES_TESTING.md](testing/T03-STRUCTURES_TESTING.md) 和
[open-questions/T03-STRUCTURES_OPEN_QUESTIONS.md](open-questions/T03-STRUCTURES_OPEN_QUESTIONS.md)，
以及
[implementation-notes/T04-INSPECT_STATUS.md](implementation-notes/T04-INSPECT_STATUS.md)、
[testing/T04-INSPECT_TESTING.md](testing/T04-INSPECT_TESTING.md) 和
[open-questions/T04-INSPECT_OPEN_QUESTIONS.md](open-questions/T04-INSPECT_OPEN_QUESTIONS.md)，
以及
[implementation-notes/T05-EXTRACT_BANDS_STATUS.md](implementation-notes/T05-EXTRACT_BANDS_STATUS.md)、
[testing/T05-EXTRACT_BANDS_TESTING.md](testing/T05-EXTRACT_BANDS_TESTING.md) 和
[open-questions/T05-EXTRACT_BANDS_OPEN_QUESTIONS.md](open-questions/T05-EXTRACT_BANDS_OPEN_QUESTIONS.md)，
以及
[implementation-notes/T06-EXTRACT_DOS_STATUS.md](implementation-notes/T06-EXTRACT_DOS_STATUS.md)、
[testing/T06-EXTRACT_DOS_TESTING.md](testing/T06-EXTRACT_DOS_TESTING.md) 和
[open-questions/T06-EXTRACT_DOS_OPEN_QUESTIONS.md](open-questions/T06-EXTRACT_DOS_OPEN_QUESTIONS.md)，
以及
[implementation-notes/T08-PLOTTING_STATUS.md](implementation-notes/T08-PLOTTING_STATUS.md)、
[testing/T08-PLOTTING_TESTING.md](testing/T08-PLOTTING_TESTING.md) 和
[open-questions/T08-PLOTTING_OPEN_QUESTIONS.md](open-questions/T08-PLOTTING_OPEN_QUESTIONS.md)，
以及
[implementation-notes/T09-CONFIG_INIT_STATUS.md](implementation-notes/T09-CONFIG_INIT_STATUS.md)、
[testing/T09-CONFIG_INIT_TESTING.md](testing/T09-CONFIG_INIT_TESTING.md) 和
[open-questions/T09-CONFIG_INIT_OPEN_QUESTIONS.md](open-questions/T09-CONFIG_INIT_OPEN_QUESTIONS.md)，
以及
[implementation-notes/T10-CONFIG_DERIVE_STATUS.md](implementation-notes/T10-CONFIG_DERIVE_STATUS.md)、
[testing/T10-CONFIG_DERIVE_TESTING.md](testing/T10-CONFIG_DERIVE_TESTING.md) 和
[open-questions/T10-CONFIG_DERIVE_OPEN_QUESTIONS.md](open-questions/T10-CONFIG_DERIVE_OPEN_QUESTIONS.md)。
`T11-CONFIG_CHECK` 已完成，设计、状态、测试矩阵和开放问题见
[architecture/T11_CONFIG_CHECK.md](architecture/T11_CONFIG_CHECK.md)、
[implementation-notes/T11-CONFIG_CHECK_STATUS.md](implementation-notes/T11-CONFIG_CHECK_STATUS.md)、
[testing/T11-CONFIG_CHECK_TESTING.md](testing/T11-CONFIG_CHECK_TESTING.md) 和
[open-questions/T11-CONFIG_CHECK_OPEN_QUESTIONS.md](open-questions/T11-CONFIG_CHECK_OPEN_QUESTIONS.md)。
`T12-CONFIG_APPLY` 已完成，设计、状态、测试矩阵和开放问题见
[architecture/T12_CONFIG_APPLY.md](architecture/T12_CONFIG_APPLY.md)、
[implementation-notes/T12-CONFIG_APPLY_STATUS.md](implementation-notes/T12-CONFIG_APPLY_STATUS.md)、
[testing/T12-CONFIG_APPLY_TESTING.md](testing/T12-CONFIG_APPLY_TESTING.md) 和
[open-questions/T12-CONFIG_APPLY_OPEN_QUESTIONS.md](open-questions/T12-CONFIG_APPLY_OPEN_QUESTIONS.md)。
`T13-KPOINTS_GENERATE` 已完成，设计、状态、测试矩阵和开放问题见
[architecture/T13_KPOINTS_GENERATE.md](architecture/T13_KPOINTS_GENERATE.md)、
[implementation-notes/T13-KPOINTS_GENERATE_STATUS.md](implementation-notes/T13-KPOINTS_GENERATE_STATUS.md)、
[testing/T13-KPOINTS_GENERATE_TESTING.md](testing/T13-KPOINTS_GENERATE_TESTING.md) 和
[open-questions/T13-KPOINTS_GENERATE_OPEN_QUESTIONS.md](open-questions/T13-KPOINTS_GENERATE_OPEN_QUESTIONS.md)。
`T14-KPOINTS_AUTO` 已完成，设计、状态、测试矩阵和开放问题见
[architecture/T14_KPOINTS_AUTO.md](architecture/T14_KPOINTS_AUTO.md)、
[implementation-notes/T14-KPOINTS_AUTO_STATUS.md](implementation-notes/T14-KPOINTS_AUTO_STATUS.md)、
[testing/T14-KPOINTS_AUTO_TESTING.md](testing/T14-KPOINTS_AUTO_TESTING.md) 和
[open-questions/T14-KPOINTS_AUTO_OPEN_QUESTIONS.md](open-questions/T14-KPOINTS_AUTO_OPEN_QUESTIONS.md)。
`T15-CI_MATRIX` 已完成，设计、状态、测试矩阵和开放问题见
[architecture/T15_CI_MATRIX.md](architecture/T15_CI_MATRIX.md)、
[implementation-notes/T15-CI_MATRIX_STATUS.md](implementation-notes/T15-CI_MATRIX_STATUS.md)、
[testing/T15-CI_MATRIX_TESTING.md](testing/T15-CI_MATRIX_TESTING.md) 和
[open-questions/T15-CI_MATRIX_OPEN_QUESTIONS.md](open-questions/T15-CI_MATRIX_OPEN_QUESTIONS.md)。
`T16-SCHEMA_HARDENING` 已完成，设计、状态、测试矩阵和开放问题见
[architecture/T16_SCHEMA_HARDENING.md](architecture/T16_SCHEMA_HARDENING.md)、
[implementation-notes/T16-SCHEMA_HARDENING_STATUS.md](implementation-notes/T16-SCHEMA_HARDENING_STATUS.md)、
[testing/T16-SCHEMA_HARDENING_TESTING.md](testing/T16-SCHEMA_HARDENING_TESTING.md) 和
[open-questions/T16-SCHEMA_HARDENING_OPEN_QUESTIONS.md](open-questions/T16-SCHEMA_HARDENING_OPEN_QUESTIONS.md)。
`T17-DOCS_GUIDES` 已完成，设计、状态、测试矩阵和开放问题见
[architecture/T17_DOCS_GUIDES.md](architecture/T17_DOCS_GUIDES.md)、
[implementation-notes/T17-DOCS_GUIDES_STATUS.md](implementation-notes/T17-DOCS_GUIDES_STATUS.md)、
[testing/T17-DOCS_GUIDES_TESTING.md](testing/T17-DOCS_GUIDES_TESTING.md) 和
[open-questions/T17-DOCS_GUIDES_OPEN_QUESTIONS.md](open-questions/T17-DOCS_GUIDES_OPEN_QUESTIONS.md)。
`T18-RELEASE_AUTOMATION`、`T19-FINAL_ACCEPTANCE` 待开始；`T21`–`T43` 已完成。
任务顺序见
[任务拆分](architecture/TASKS.md)和[路线图](architecture/ROADMAP.md)。

交互菜单扩展的未排期设计草案见
[MENU_INPUT 设计草案](architecture/MENU_INPUT.md)；确认范围后再分配任务编号。

## 语言约定

- `AGENTS.md`、`DEVELOPMENT.md` 和 `AI_END_TO_END_WORKFLOW.md` 使用英文。
- 架构、实施、测试和待决问题任务文档默认使用中文，保留符号、路径、命令、单位和证据。
- Git 提交主题使用英文 `type(scope): description`。

设计文档原件位于仓库外的 `../ares-tools-design.md`；仓库内副本是本项目的开发依据，后续修改
以仓库内副本为准。
