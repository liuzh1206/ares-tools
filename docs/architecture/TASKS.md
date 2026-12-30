# 任务拆分（WBS）

- 更新日期：2026-12-25
- 来源：[路线图](ROADMAP.md)、[总体设计](ARES_TOOLS_DESIGN.md)第 11 节、
  [软件架构](SOFTWARE_ARCHITECTURE.md)、
  [源码架构](SOURCE_ARCHITECTURE.md)
- 状态：`T01-CLI_BASELINE`、`T02-VOCABULARY`、`T03-STRUCTURES`、`T04-INSPECT`、
  `T05-EXTRACT_BANDS`、`T06-EXTRACT_DOS`、`T08-PLOTTING`（能带/DOS）、
  `T09-CONFIG_INIT` 已完成；`T07-EXTRACT_OPTICS` 按用户要求跳过（光学后处理由 T37 设计接管）；
  `T10-CONFIG_DERIVE`、`T11-CONFIG_CHECK`、`T12-CONFIG_APPLY` 已完成；
  `T13-KPOINTS_GENERATE`、`T14-KPOINTS_AUTO`、`T15-CI_MATRIX`、`T16-SCHEMA_HARDENING` 已完成；
  `T17-DOCS_GUIDES`、`T20-INTERACTIVE_MENU`、`T21-LATTICE_EDIT`、`T22-OPTICS_INPUT`、
  `T23-PAO_PROJECTION`、`T24-PAO_PROPERTIES`、`T25-NSCF_INPUT` 已完成；
  `T26-PYTHON_INPUT_API`、`T27-PAO_STAGE_SYNC`、`T28-NSCF_KPOINT_RULES`、
  `T29-TOML_RENDERING`、`T30-CONFIG_INIT_OUTPUT`、`T31-NOTE_SEVERITY` 已完成；
  `T32-PLOT_AXES`、`T33-PLOT_WINDOW`、`T34-SCALAR_FERMI`、`T35-WIDE_EXPORT`、
  `T36-ARTIFACT_LOOKUP`、`T37-EXTENDED_POSTPROCESS`（R1–R4）已完成；
  `T38-EPC_INPUT`、`T39-PAO_PLOTS`、`T40-FRAMEWORK_REFRESH` 已完成；
  本文件是任务拆分与依赖索引，
  不替代任务三件套记录。
- 说明：每个 `<TASK>` 开始时按[AI 开发流程](../AI_END_TO_END_WORKFLOW.md)创建以下三份文档，
  在 R0 阶段提交后再修改生产代码：
  其中 `<TASK>` 使用 `T01-CLI_BASELINE` 形式的任务编号。
  - `docs/implementation-notes/<TASK>_STATUS.md`
  - `docs/testing/<TASK>_TESTING.md`
  - `docs/open-questions/<TASK>_OPEN_QUESTIONS.md`

## 任务总表

| 任务 | 里程碑 | 依赖 | 目标 | 状态 |
| --- | --- | --- | --- | --- |
| `T01-CLI_BASELINE` | M1 | — | CLI 入口、版本、退出码、非 TTY 行为 | 已完成 |
| `T02-VOCABULARY` | M1 | — | ARES 名称/作用域/枚举编号词表 | 已完成 |
| `T03-STRUCTURES` | M1 | — | ares.cell 结构读取 | 已完成 |
| `T04-INSPECT` | M1 | `T01-CLI_BASELINE`、`T02-VOCABULARY` | 运行上下文、报告和产物检查 | 已完成 |
| `T05-EXTRACT_BANDS` | M2 | `T04-INSPECT` | `.eigen.dat`/`.bands.dat` 提取与导出 | 已完成 |
| `T06-EXTRACT_DOS` | M2 | `T04-INSPECT`、`T05-EXTRACT_BANDS` | `.dos.dat`/`.pdos.dat` 提取与导出 | 已完成 |
| `T07-EXTRACT_OPTICS` | M2 | `T04-INSPECT` | `.optics.dat` 提取与导出 | 跳过（光学后处理由 T37 设计接管） |
| `T08-PLOTTING` | M2 | `T05-EXTRACT_BANDS`、`T06-EXTRACT_DOS` | matplotlib 能带/DOS 绘图（光学暂缓） | 已完成（能带/DOS；光学由 T37 接管） |
| `T09-CONFIG_INIT` | M3 | `T01-CLI_BASELINE`、`T02-VOCABULARY`、`T03-STRUCTURES` | 从 ares.cell 生成 scf/relax/vc-relax/md 配置 | 已完成 |
| `T10-CONFIG_DERIVE` | M3 | `T02-VOCABULARY`、`T09-CONFIG_INIT`、`T03-STRUCTURES` | 基于现有输入生成目标任务配置（固定势任务保留 SCF 源约束）；CLI 入口已由 T25 移除 | 已完成 |
| `T11-CONFIG_CHECK` | M3 | `T02-VOCABULARY` | 配置语法/名称/枚举/必填检查 | 已完成 |
| `T12-CONFIG_APPLY` | M3 | `T02-VOCABULARY`、`T11-CONFIG_CHECK` | 顶层 section 安全合并 | 已完成 |
| `T13-KPOINTS_GENERATE` | M3 | `T01-CLI_BASELINE`、`T02-VOCABULARY`、`T03-STRUCTURES`、`T11-CONFIG_CHECK` | gamma/automatic/spacing/reduced/explicit/手动 line 片段 | 已完成 |
| `T14-KPOINTS_AUTO` | M3 | `T13-KPOINTS_GENERATE`、`T03-STRUCTURES` | ASE 1D/2D/3D 自动路径 | 已完成 |
| `T15-CI_MATRIX` | M4 | M1–M3 | 解决 OQ-07，建立 CI 矩阵 | 已完成 |
| `T16-SCHEMA_HARDENING` | M4 | M1–M3 | 真实夹具、schema 负例和打包测试 | 已完成 |
| `T17-DOCS_GUIDES` | M4 | M1–M3 | 用户指南、兼容说明和文档索引 | 已完成 |
| `T18-RELEASE_AUTOMATION` | M4 | `T15-CI_MATRIX`、`T16-SCHEMA_HARDENING` | 发布检查、TestPyPI/PyPI 流程 | 未开始 |
| `T19-FINAL_ACCEPTANCE` | M4 | 所有 M1–M3 任务 | 阶段 1 验收和 `1.0.0` 决策 | 未开始 |
| `T20-INTERACTIVE_MENU` | 后续 | `T01-CLI_BASELINE`、`T09-CONFIG_INIT`、`T10-CONFIG_DERIVE`、`T11-CONFIG_CHECK`、`T12-CONFIG_APPLY`、`T13-KPOINTS_GENERATE` | 编号交互菜单、状态化 `Input file generation`、固定摘要区域 | 已完成 |
| `T21-LATTICE_EDIT` | M5 | `T02-VOCABULARY`、`T03-STRUCTURES`、`T09-CONFIG_INIT`、`T10-CONFIG_DERIVE`、`T20-INTERACTIVE_MENU` | `ares.cell` 写回；超胞、固定原子方向组合、真空层、二维材料沿 z 居中；vc-relax 晶格约束 | 已完成 |
| `T22-OPTICS_INPUT` | M5 | `T02-VOCABULARY`、`T10-CONFIG_DERIVE`、`T20-INTERACTIVE_MENU` | optics 直接输入参数与菜单输入；保留 fragment 方式 | 已完成 |
| `T23-PAO_PROJECTION` | M5 | `T02-VOCABULARY`、`T10-CONFIG_DERIVE`、`T20-INTERACTIVE_MENU` | SCF/NSCF 后的 PAO 投影、ACBN0/EACBN0 迭代求 U/V 输入生成 | 已完成 |
| `T24-PAO_PROPERTIES` | M5 | `T02-VOCABULARY`、`T10-CONFIG_DERIVE`、`T20-INTERACTIVE_MENU`、`T23-PAO_PROJECTION` | PAO 投影、U/V 求解、性质计算三阶段输入与独立 `ares-pao` 性质输入；使用直接选项 | 已完成 |
| `T25-NSCF_INPUT` | M5 | `T10-CONFIG_DERIVE`、`T20-INTERACTIVE_MENU`、`T23-PAO_PROJECTION` | NSCF/bands/DOS/PDOS/optics 输入生成合并为顶层 `nscf` 命令和菜单第二项；重命名菜单第 1/2 项；删除 `config derive` | 已完成 |
| `T26-PYTHON_INPUT_API` | M6 | `T02-VOCABULARY`、`T09-CONFIG_INIT`、`T10-CONFIG_DERIVE`、`T23-PAO_PROJECTION`、`T24-PAO_PROPERTIES` | 可写的 `AresInput` Python 输入对象；模板构造、自动建块、任意参数读写和写出检查 | 已完成 |
| `T27-PAO_STAGE_SYNC` | M7 | `T23-PAO_PROJECTION`、`T24-PAO_PROPERTIES`、`T26-PYTHON_INPUT_API` | 对齐 ARES2026 的 PAO 阶段规则：`pao_sparse`、`pao_hrs_full_fft`、模型变换和 standalone post-processing | 已完成 |
| `T28-NSCF_KPOINT_RULES` | M5 | `T25-NSCF_INPUT` | 修正固定势 k 点规则：`nscf` 接受全部模式，`bands` 继续要求 line/explicit，其他任务任意模式只对 ARES 不支持的 line 给 warning | 已完成 |
| `T29-TOML_RENDERING` | 后续 | `T09-CONFIG_INIT`、`T13-KPOINTS_GENERATE`、`T22-OPTICS_INPUT` | 双层数组多行化、共享 TOML 渲染器、派生输入和 optics 字段注释 | 已完成 |
| `T30-CONFIG_INIT_OUTPUT` | 后续 | `T09-CONFIG_INIT` | `config init` 默认输出改为 `<task>.toml`，菜单同步 | 已完成 |
| `T31-NOTE_SEVERITY` | 后续 | `T14-KPOINTS_AUTO`、`T20-INTERACTIVE_MENU` | 自动 k 路径说明改为 note；菜单确认默认不被 note 改变 | 已完成 |
| `T32-PLOT_AXES` | 后续 | `T05-EXTRACT_BANDS`、`T06-EXTRACT_DOS`、`T08-PLOTTING` | 能带横轴高对称点/范围、纵轴 E-E_F；DOS/PDOS 纵轴规则和 Fermi 竖线 | 已完成 |
| `T33-PLOT_WINDOW` | 后续 | `T08-PLOTTING`、`T32-PLOT_AXES` | 能带图可选能量窗口，默认全范围，只设置 y 轴显示范围 | 已完成 |
| `T34-SCALAR_FERMI` | 后续 | `T08-PLOTTING`、`T32-PLOT_AXES` | 绘图统一使用标量 Fermi 能；优先从 JSON 报告取标量，不画两条 Fermi 线 | 已完成 |
| `T35-WIDE_EXPORT` | 后续 | `T05-EXTRACT_BANDS`、`T06-EXTRACT_DOS`、`T34-SCALAR_FERMI` | 能带/DOS 宽表输出，方便直接导入 Origin 画图 | 已完成 |
| `T36-ARTIFACT_LOOKUP` | 后续 | `T04-INSPECT`、`T05-EXTRACT_BANDS`、`T06-EXTRACT_DOS`、`T08-PLOTTING` | 数据后处理和绘图的输入产物定位：配置 outdir/prefix、outdir 搜索、`--file` 兜底 | 已完成 |
| `T37-EXTENDED_POSTPROCESS` | 后续 | `T05-EXTRACT_BANDS`、`T06-EXTRACT_DOS`、`T08-PLOTTING`、`T35-WIDE_EXPORT`、`T36-ARTIFACT_LOOKUP` | 原生 ARES 光学、`ares-pao` 文本结果和 ARES-EPC 文本/YAML 结果的提取与绘图 | R1–R4 已完成 |
| `T38-EPC_INPUT` | 后续 | `T09-CONFIG_INIT`、`T25-NSCF_INPUT`、`T20-INTERACTIVE_MENU` | ARES-EPC 控制输入生成（`phonon`/`elph`/`superconductor`）和一级 `ARES-EPC input generation` 菜单 | 已完成 |
| `T39-PAO_PLOTS` | 后续 | `T37-EXTENDED_POSTPROCESS`、`T38-EPC_INPUT` | PAO 独立绘图模块和按类型分派的 PAO 结果绘图 | 已完成 |
| `T40-FRAMEWORK_REFRESH` | 后续 | `T20-INTERACTIVE_MENU`、`T25-NSCF_INPUT`、`T37-EXTENDED_POSTPROCESS`、`T38-EPC_INPUT` | 菜单表述/文档、EPC 输入规范、`main`/`menu` 拆分、功能审计 | 已完成 |
| `T41-ARES_IO_SYNC` | 后续 | `T23-PAO_PROJECTION`、`T24-PAO_PROPERTIES`、`T27-PAO_STAGE_SYNC`、`T37-EXTENDED_POSTPROCESS` | 对齐 ARES2026 PAO 输入阶段、FFT 并行字段、路径解析和新输出格式 | 已完成 |
| `T42-INPUT_DRIVEN_MENUS` | 后续 | `T05-EXTRACT_BANDS`、`T06-EXTRACT_DOS`、`T23-PAO_PROJECTION`、`T24-PAO_PROPERTIES`、`T25-NSCF_INPUT`、`T26-PYTHON_INPUT_API`、`T37-EXTENDED_POSTPROCESS`、`T39-PAO_PLOTS`、`T41-ARES_IO_SYNC` | 菜单解析 ARES/ARES-EPC 输入状态；按输入限制后处理并支持数字多选；多 kind CLI；生成表单回填源设置 | 已完成（R1–R5） |
| `T43-PAO_MINIMAL_INPUT` | 后续 | `T24-PAO_PROPERTIES`、`T41-ARES_IO_SYNC`、`T42-INPUT_DRIVEN_MENUS` | 把 `pao properties` 生成改成最小 `ares-pao` 输入：`[control]` 仅 prefix/outdir，加 `[pao]`，`pao_bands` 时补 line `[kpoints]`；outdir 重定位和快照覆盖保护 | 已完成（R1–R2） |
| `T44-EPC_V1_SYNC` | 后续 | `T37-EXTENDED_POSTPROCESS`、`T38-EPC_INPUT` | 同步 ARES-EPC v1.0.0 输入键/默认值和 88 键注册表；解析 `artifact: sc_tc` 超导结果 | 进行中（R1） |

依赖关系：

```text
T01-CLI_BASELINE, T02-VOCABULARY -> T04-INSPECT
T04-INSPECT -> T05-EXTRACT_BANDS, T06-EXTRACT_DOS, T07-EXTRACT_OPTICS -> T08-PLOTTING
T01-CLI_BASELINE, T02-VOCABULARY, T03-STRUCTURES -> T09-CONFIG_INIT -> T10-CONFIG_DERIVE
T02-VOCABULARY -> T11-CONFIG_CHECK -> T12-CONFIG_APPLY
T01-CLI_BASELINE, T02-VOCABULARY, T03-STRUCTURES, T11-CONFIG_CHECK -> T13-KPOINTS_GENERATE -> T14-KPOINTS_AUTO
M1–M3 完成 ─> T15-CI_MATRIX / T16-SCHEMA_HARDENING / T17-DOCS_GUIDES ─> T18-RELEASE_AUTOMATION ─> T19-FINAL_ACCEPTANCE
T02-VOCABULARY, T03-STRUCTURES, T09-CONFIG_INIT, T10-CONFIG_DERIVE, T20-INTERACTIVE_MENU -> T21-LATTICE_EDIT
T02-VOCABULARY, T10-CONFIG_DERIVE, T20-INTERACTIVE_MENU -> T22-OPTICS_INPUT
T02-VOCABULARY, T10-CONFIG_DERIVE, T20-INTERACTIVE_MENU -> T23-PAO_PROJECTION -> T24-PAO_PROPERTIES
T05-EXTRACT_BANDS, T06-EXTRACT_DOS, T08-PLOTTING, T35-WIDE_EXPORT, T36-ARTIFACT_LOOKUP -> T37-EXTENDED_POSTPROCESS
T09-CONFIG_INIT, T25-NSCF_INPUT, T20-INTERACTIVE_MENU -> T38-EPC_INPUT
T05-EXTRACT_BANDS, T06-EXTRACT_DOS, T08-PLOTTING, T37-EXTENDED_POSTPROCESS -> T39-PAO_PLOTS
T20-INTERACTIVE_MENU, T25-NSCF_INPUT, T37-EXTENDED_POSTPROCESS, T38-EPC_INPUT -> T40-FRAMEWORK_REFRESH
T05-EXTRACT_BANDS, T06-EXTRACT_DOS, T23-PAO_PROJECTION, T24-PAO_PROPERTIES, T25-NSCF_INPUT, T26-PYTHON_INPUT_API, T37-EXTENDED_POSTPROCESS, T39-PAO_PLOTS, T41-ARES_IO_SYNC -> T42-INPUT_DRIVEN_MENUS
T24-PAO_PROPERTIES, T41-ARES_IO_SYNC, T42-INPUT_DRIVEN_MENUS -> T43-PAO_MINIMAL_INPUT
T37-EXTENDED_POSTPROCESS, T38-EPC_INPUT -> T44-EPC_V1_SYNC
```

## M1：核心基础与 `inspect`（目标版本 `0.2.0`）

### `T01-CLI_BASELINE`

- 范围：`cli/main.py`、`cli/__init__.py`、`__main__.py`、`core/errors.py`；建立 CLI 骨架和错误契约。
- 不做：具体子命令的业务实现（留给 M2/M3 的任务）、交互菜单内容（阶段 2）。
- 依赖：无。
- 子任务：
  - `CLI-01` 错误层级与退出码：在 `core/errors.py` 定义 `AresToolsError` 基类（兜底退出码 1）
    及 `UsageError`/`InputError`/`ArtifactError`/`FileIOError`/`OptionalDependencyError`；
    定义退出码 0–6 的映射规则。
  - `CLI-02` 参数框架：根 parser、`--version`、子命令注册接口和统一分派入口；
    为后续命令预留 `--dir`/`--config`/`--prefix`/`--outdir` 公共选项约定。
  - `CLI-03` 入口行为：`arestools` 和 `python -m ares_tools` 都能进入 `main(argv) -> int`；
    `--version` 输出包版本及支持的 ARES 报告 schema；有子命令时严格不等待 stdin。
  - `CLI-04` 无参数与菜单：TTY 时进入最小菜单（`1 help`、`2 version`、`0 exit`，菜单调用
    同一个 `main(argv)` 并打印等价命令行）；非 TTY 时打印帮助并以退出码 2 退出，不阻塞。
  - `CLI-05` 错误到退出码：统一捕获项目异常，写 stderr 可操作消息（英文）；未知内部异常
    不被伪装为成功。
  - `CLI-06` 测试：`--version`、最小菜单、无参数非 TTY、退出码 1–6、stdout/stderr 分离、
    `main()` 单元测试和 `python -m ares_tools` 集成测试。
- 验收：`arestools --version` 可用；非 TTY 无参数不等待且退出 2；最小菜单提供 help/version/
  exit；错误退出码符合设计 4.4（0–6）；根命令和 `python -m ares_tools` 行为一致；
  CLI 可在不预先加载 ASE 或 matplotlib 的情况下导入。
- 主要文件：`src/ares_tools/cli/*`、`src/ares_tools/__main__.py`、`src/ares_tools/core/errors.py`。
- 后续文档：`T01-CLI_BASELINE_STATUS.md`、`T01-CLI_BASELINE_TESTING.md`、`T01-CLI_BASELINE_OPEN_QUESTIONS.md`。

### `T02-VOCABULARY`

- 范围：`ares/vocabulary.py`；ARES 输入文本的大写/规范小写名称、作用域和枚举编号层。
- 前置要求：按 ARES 输入规范确定名称表、枚举编号表和布尔键的覆盖范围；本项目不复制 ARES 源码。
- 依赖：无。
- 子任务：
  - `VOC-01` 范围冻结：按 ARES 输入规范整理根块名、逐层表作用域、大写与规范小写键名、布尔键
    和枚举编号的覆盖表；记录覆盖范围、未支持项和验证方式。
  - `VOC-02` 名称表：根块名、逐层表作用域、大写与规范小写名称的对应；实现同表大小写冲突
    检测和同名键按 scope 解析（如 `KMODE`/`WMODE`、`WIDTH`）；其他拼写报错。
  - `VOC-03` 枚举编号：保存所有枚举的 `编号=词` 映射，保证编号只追加；生成可读的合法值错误提示。
  - `VOC-04` 读取转换：解析 TOML 表后按作用域把大写或规范小写名称转为内部规范名；枚举键
    接受 ARES 枚举词或数字，布尔接受 `true`/`false` 或 `1`/`0`；处理数组枚举和 `input_dft`
    的内置/libxc 编号空间；拒绝未知枚举词和其他不支持写法。
  - `VOC-05` 写出规则：内部规范名转 ARES 大写名称、内部枚举转数字编号；给出嵌套 section 的
    大写路径；输出一律大写名称和数字枚举。
  - `VOC-06` 测试：大写/规范小写名称、枚举词或数字映射到同一内部模型；同表大小写冲突、未知
    枚举词、越界编号、作用域错误、`input_dft` 特例；生成结果一律大写名称和数字枚举。
- 验收：同一字段的大写/规范小写写法得到同一内部模型；生成一律大写+数字；不存在绕过
  `vocabulary` 的硬编码名称/编号；不直接依赖或导入 `spglib`。
- 主要文件：`src/ares_tools/ares/vocabulary.py`。
- 后续文档：`T02-VOCABULARY_STATUS.md`、`T02-VOCABULARY_TESTING.md`、`T02-VOCABULARY_OPEN_QUESTIONS.md`。

### `T03-STRUCTURES`

- 范围：`ares/structures.py`；ARES 原生 `ares.cell` 格式的只读结构模型和解析器。
- 不做：写回结构、生成超胞/表面、CIF/XYZ 等未支持格式、POSCAR 旧缩放/兼容语义。
- 依赖：无。
- 子任务：
  - `STR-01` 结构模型：晶格、分数/笛卡尔坐标、物种/元素编号、可选的逐原子逐轴运动标志；
    单位约定；只读。
  - `STR-02` ares.cell 语法：标题、单个正缩放、三行晶格、物种标签和原子数、Direct/Cartesian、
    逐原子坐标；标题行后的空行和 `#` 注释；可选三个运动标志（`0/1` 或 `F/T`）；
    为兼容接受 `Selective dynamics` 行。
  - `STR-03` 校验与错误：单个正缩放（拒绝负体积/三分量缩放）、物种标签唯一且非空、计数匹配、
    坐标有限、晶格非退化、运动标志合法；错误包含行号和原因。
  - `STR-04` 测试与夹具：在 `tests/fixtures/structures/` 加入有效/无效 ares.cell，检查注释、
    运动标志、坐标模式、单位、坐标转换和错误；不修改源文件。
- 验收：真实 ares.cell 夹具可读并保留运动标志；格式/坐标/原子数/标志错误明确退出 3；
  无 ARES 可执行文件依赖；不接受 POSCAR 旧缩放语义。
- 主要文件：`src/ares_tools/ares/structures.py`、`tests/fixtures/structures/`。
- 后续文档：`T03-STRUCTURES_STATUS.md`、`T03-STRUCTURES_TESTING.md`、`T03-STRUCTURES_OPEN_QUESTIONS.md`。

### `T04-INSPECT`

- 范围：`ares/artifacts.py`、`ares/config.py` 的最小读取层和 `inspect` 子命令；不解析科学
  数据文件（留给 M2）。
- 依赖：`T01-CLI_BASELINE`、`T02-VOCABULARY`。
- 子任务：
  - `INS-01` 运行上下文：解析 `--dir`/`--config`（默认 `ares.toml`）/`--prefix`/`--outdir`，
    读取配置中的 `CALC`、`PREFIX`、`OUTDIR` 等并规范化。
  - `INS-02` 报告解析：读取 `<outdir>/<prefix>.json` schema 1；校验必需字段；区分 `status`
    与 `summary.converged`；忽略未知可选字段但拒绝不支持 schema。
  - `INS-03` 产物发现：只从报告 `artifacts` 列表、解析后的配置和显式路径确定产物；按后缀映射
    内部 kind，检查存在性；不扫描目录。
  - `INS-04` 输出：文本摘要和稳定 `--json` schema 1；包含目录、配置、报告、calculation/status、
    converged、prefix/outdir、产物列表；报告缺失/字段不全时明确报错。
  - `INS-05` 测试：真实 ARES 小算例夹具；非 TTY、`--json`、stdout 纯净性、错误退出码、
    `.log` 不被作为科学数据源。
- 验收：真实夹具上 `inspect` 可定位报告和产物；缺报告/不支持 schema 退出非零；输出字段与
  架构定义一致。
- 主要文件：`src/ares_tools/ares/artifacts.py`、`src/ares_tools/ares/config.py`、
  `src/ares_tools/cli/main.py`、`src/ares_tools/core/schemas.py`。
- 后续文档：`T04-INSPECT_STATUS.md`、`T04-INSPECT_TESTING.md`、`T04-INSPECT_OPEN_QUESTIONS.md`。

## M2：结果提取与绘图（目标版本 `0.3.0`）

### `T05-EXTRACT_BANDS`

- 范围：`results/bands.py`、`results/_common.py`、`core/schemas.py`、`core/export.py`、
  `core/fs.py`、`ares/config.py` 的 line path TOML 读取兼容和 `bands extract`；读取
  `.eigen.dat` 或 `.bands.dat`，筛选并导出 `Dataset`。
- 依赖：`T04-INSPECT`、`T05-EXTRACT_BANDS`、`T01-CLI_BASELINE`。
- 子任务：
  - `BND-00` 读取兼容：`config.load` 接受 ARES line k 路径的混合类型数组；保持标准 TOML
    的名称/枚举/标量校验。
  - `BND-01` 文件头/schema：识别 eigen schema 1、bands schema 1/2 的头、列名、单位、节点和
    spin 元数据；`unavailable` 可选字段映射缺失值；不支持版本失败。
  - `BND-02` 数据模型：`EigenData`/`BandData`，保留自旋编号、1-based 索引、k 权重/占据和
    `path_coordinate`。
  - `BND-03` 筛选：`--spin`、`--band-range MIN MAX`、`--energy-window MIN MAX` +
    `--energy-unit ha|ev`；保留原始精度，空结果报错。
  - `BND-04` 导出与 CLI：`to_dataset` → CSV/TSV/JSON；T35 增加宽表和 `.dat`；T36 增加统一
    输入定位；`--file` 显式覆盖；默认 stdout/CSV，`-o`/`--output`、`--force`、原子写入；
    退出码 2/3/4/5。
  - `BND-05` 测试：真实 `.eigen.dat`/`.bands.dat` 夹具、标量与共线自旋、坏行/错列/不支持 schema、
    stdout 纯净性。
- 验收：导出列/单位/schema 符合设计 7.6；筛选不改变其余字段；坏文件不被部分输出。
- 主要文件：`src/ares_tools/results/bands.py`、`results/_common.py`、`core/schemas.py`、
  `core/export.py`、`core/fs.py`、`ares/config.py`、`cli/main.py`。
- 后续文档：`T05-EXTRACT_BANDS_STATUS.md`、`T05-EXTRACT_BANDS_TESTING.md`、
  `T05-EXTRACT_BANDS_OPEN_QUESTIONS.md`。

### `T06-EXTRACT_DOS`

- 范围：`results/dos.py`、`dos extract`；总 DOS 与 PDOS。
- 依赖：`T04-INSPECT`、`T01-CLI_BASELINE`。
- 子任务：
  - `DOS-01` DOS 解析：`.dos.dat` schema 1、标量 4 列/自旋 6 列、单位 states/eV 和 Fermi 头。
  - `DOS-02` PDOS 解析：`.pdos.dat` schema 1、`# channel=...`、通道标签、自旋附加列。
  - `DOS-03` 筛选/导出：`--kind total|pdos`、`--spin`、Dataset 转换和 CSV/TSV/JSON；
    T35 增加宽表和 `.dat`，T36 增加统一输入定位。
  - `DOS-04` CLI 与测试：真实夹具、坏行/列数错误、通道标签和单位、退出码。
- 验收：不重算 DOS；通道标签和自旋列保留；缺失/坏格式明确失败。
- 主要文件：`src/ares_tools/results/dos.py`、`core/schemas.py`、`cli/main.py`；复用
  `results/_common.py`、`core/export.py`、`core/fs.py`。
- 后续文档：`T06-EXTRACT_DOS_STATUS.md`、`T06-EXTRACT_DOS_TESTING.md`、`T06-EXTRACT_DOS_OPEN_QUESTIONS.md`。

### `T07-EXTRACT_OPTICS`

- 范围：`results/optics.py`、`optics extract`；`.optics.dat` 的 13 列表和静态零频值。
- 依赖：`T04-INSPECT`、`T01-CLI_BASELINE`。
- 子任务：
  - `OPT-01` 表头/schema：校验 schema 1、`energy_unit=eV`、`tensor_order`、`momentum_unit`、
    `normalization`、`static_epsilon_*`。
  - `OPT-02` 数据模型：六个复分量（`xx,yy,zz,xy,xz,yz`）和静态值、能量网格。
  - `OPT-03` 导出与 CLI：六个分量的实/虚列、能量电子伏特、CSV/TSV/JSON。
  - `OPT-04` 测试：真实 `.optics.dat` 夹具、表头缺失/顺序错误、坏行、legacy 明确失败。
- 验收：不重算介电函数、不做 Drude/带内项；单位与张量顺序在元数据中保留。
- 主要文件：`src/ares_tools/results/optics.py`、`results/_common.py`、`cli/main.py`。
- 后续文档：`T07-EXTRACT_OPTICS_STATUS.md`、`T07-EXTRACT_OPTICS_TESTING.md`、
  `T07-EXTRACT_OPTICS_OPEN_QUESTIONS.md`。

### `T08-PLOTTING`

- 范围：`plotting/*`、`bands plot`/`dos plot`；只消费 M2 数据模型。`optics plot` 按用户要求
  暂缓。
- 依赖：`T05-EXTRACT_BANDS`、`T06-EXTRACT_DOS`、`matplotlib`（基础依赖）。
- 子任务：
  - `PLT-01` 公共行为：无显示环境默认 `Agg`、保存路径、`--show` 显式、PNG/PDF/SVG、无静默
    单位改写；matplotlib 只在绘图入口导入。
  - `PLT-02` 能带图：路径弧长/索引、`# node` 高对称刻度、`E - E_F`、自旋同轴两色。
  - `PLT-03` DOS/PDOS 图：总 DOS/投影通道、自旋、能量窗和 Fermi 线、通道标签。
  - `PLT-04` 光学图：六分量选择、实部/虚部、eV 横轴（按用户要求暂缓）。
  - `PLT-05` 测试：直接运行 Agg 绘图 smoke test；显式输出路径、无显示环境不弹窗、数据/单位
    不被改写。
- 验收：能带和 DOS/PDOS plot 命令可生成预期格式图片；不解析原始文件；`--show` 不默认触发。
- 主要文件：`src/ares_tools/plotting/*`、`cli/main.py`、`core/fs.py`。
- 后续文档：`T08-PLOTTING_STATUS.md`、`T08-PLOTTING_TESTING.md`、`T08-PLOTTING_OPEN_QUESTIONS.md`。

## M3：配置生成与 k 点（目标版本 `0.4.0`）

### `T09-CONFIG_INIT`

- 范围：`ares/config.py` 的自包含任务（scf/relax/vc-relax/md）初始配置生成和 `config init`；
  固定势任务仍由 `T10-CONFIG_DERIVE` 基于现有 SCF 输入生成；T10 也支持其他目标任务。
- 依赖：`T01-CLI_BASELINE`、`T02-VOCABULARY`、`T03-STRUCTURES`。
- 子任务：
  - `CFI-01` CLI/参数：`--task scf|relax|vc-relax|md`、`--structure`、`--kpoints`（模式或片段）、直接 k 点采样参数、重复
    `--species LABEL:PSEUDO`、`--pseudo-dir`、`--nspin 1|2|4`、`--lspinorb`、
    `--starting-magnetization`、`--spin-angle`、`--input-dft`、`--xc-backend`、
    `--vdw-correction`（默认 none；D3/D3M）、`--hubbard`/`--hubbard-atom`、
    `--dftu-formulation`/`--dftu-projector`、`--v-pairs`、`--ecut`、`--erho`、
    `--fft-grid`、`--prefix`、`--outdir`、`-o|--output`、`--force`。
  - `CFI-02` 结构/物种校验：标签与结构一致；未给 `--species` 时默认 `<LABEL>.upf`，显式映射
    完整且不自动选择其他赝势；磁化/自旋角与 `NSPIN` 条件匹配；Hubbard 物种/原子/U/J 输入
    校验；`STRUCT`/`PPDIR` 路径相对输出 TOML。
  - `CFI-03` 任务配置：写入任务对应的 `CALC`（scf=0、relax=5、vc-relax=6、md=7）；
    最小 `[CTRL]`、`[[SPEC]]`、基础 `[SYS]`（ECUT/ERHO/NBND/OCC/SMEAR/DEGAUSS）、可选
    `[ADV.DFTU]`、`[SYMMET]`（默认 true，hybrid false）、`[KPTS]`（来自必填 `--kpoints`
    片段）、基础 `[ELEC]`/`[ION]`/`[LATT]`/任务 `[OUT]`，全部使用大写名称和数字枚举；
    SCF/relax/vc-relax 显式写 `FORCES`/`STRESS = true`；显式 cutoff/FFT/XC/vdW/自旋/U/V
    写入对应字段；
    relax/vc-relax 使用 ARES 默认优化器，不猜收敛阈值；md 给出当前 ARES 不支持的可见警告；
    默认 `PREFIX` 由 cell 物种标签与原子数按顺序拼接（如 `Si2O2`），默认 `OUTDIR = "out"`，
    两者显式写入且可覆盖；wannier/pao 与固定势任务不在本任务生成。
  - `CFI-04` 写出安全：默认 `<task>.toml`；原子写入、默认不覆盖已有输出、显式 `--force`
    才覆盖、失败不留下半成品、不覆盖源结构。
  - `CFI-05` 测试：四个自包含任务的配置生成、`CALC` 映射、md 警告、默认/覆盖
    `PREFIX`/`OUTDIR`、显式 cutoff/FFT grid；`NSPIN`/`DFT`/`XCBACK`/`VDWCORR`/
    `DFTU`/`VPAIRS` 映射；自旋/磁化/角度/SOC 条件；生成配置可被 ARES 解析/准备流程检查
    （能提供时）；不猜泛函；错误退出码。
- 验收：从 `ares.cell` 生成 scf/relax/vc-relax/md 最小配置；与 `T10-CONFIG_DERIVE` 合起来
  覆盖除 Wannier/PAO 外的全部 ARES 计算任务；默认 `PREFIX`/`OUTDIR` 正确且可覆盖；无明确
  科学输入时不生成赝势/泛函选择；输出大写名称+数字枚举；源结构不被修改。
- 主要文件：`src/ares_tools/ares/config.py`、`ares/structures.py`、`ares/vocabulary.py`、
  `core/fs.py`、`cli/main.py`。
- 后续文档：`T09-CONFIG_INIT_STATUS.md`、`T09-CONFIG_INIT_TESTING.md`、`T09-CONFIG_INIT_OPEN_QUESTIONS.md`。

### `T10-CONFIG_DERIVE`

- 范围：`ares/config.py` 的 `config derive`：从现有 ARES 输入生成任意目标任务（Wannier/PAO
  除外）；固定势目标保留既有 SCF 源与源态匹配规则。
- 依赖：`T02-VOCABULARY`、`T09-CONFIG_INIT`（配置模型/写出）、`T03-STRUCTURES`（覆盖结构时
  校验）。
- 子任务：
  - `CFD-01` 源回读：读取任意 `CALC` 的源配置，大写或规范小写名称转换成内部模型；未知字段
    按 T02 规则保留。
  - `CFD-02` 目标任务：支持除 Wannier/PAO 外的全部目标任务；自包含任务允许覆盖源参数，
    固定势任务保留既有规则（必须基于 SCF 源、源态参数不可覆盖）。
  - `CFD-03` 科学参数覆盖：自包含目标支持 `--structure`、`--species`、`--pseudo-dir`、
    `--input-dft`、`--xc-backend`、`--nspin`、`--ecut`、`--erho`、`--fft-grid`；覆盖结构时
    重新校验物种映射；固定势目标对源态参数覆盖直接报错并提示重新生成 SCF。
  - `CFD-04` 任务变换：目标 `CALC`；固定势目标的 `POTSRC=2`、`NBND` 规则；固定势任务不自动
    增大 `NBND`；自包含目标不强制 `POTSRC`。
  - `CFD-05` k 点/光学片段：`--kpoints` 规范化；`bands`/`nscf` 缺片段直接报错；
    `dos`/`pdos`/`optics` 默认复用源网格；`[OPT]` 覆盖。
  - `CFD-06` 输出策略：不继承源 `[OUT]`，写任务 `[OUT]` 基础；optics 不写 `SAVEEIG`；
    补齐 `[SYS]`/`[ELEC]`/`[SYMMET]` 和任务默认，移除固定势源 `FORCES`/`STRESS`；
    PAO 目标不写 `[OUT]`；原子写入、不覆盖源。
  - `CFD-07` 测试：任意源/任意非 Wannier/PAO 目标、源计算类型变化、显式参数覆盖、固定势
    SCF 源约束、缺少 k 点、源 `[OUT]` 不继承、大小写名称/数字枚举输入、错误退出码。
- 验收：派生文件一律使用大写名称/数字枚举；自包含目标可显式覆盖源参数并重新校验；
  固定势目标保持既有 SCF 源与源态参数约束；目标任务约束全部可测；与 `T09-CONFIG_INIT`
  合起来覆盖除 Wannier/PAO 外的全部 ARES 计算任务。
- 主要文件：`src/ares_tools/ares/config.py`、`core/fs.py`、`ares/vocabulary.py`、`cli/main.py`。
- 后续文档：`T10-CONFIG_DERIVE_STATUS.md`、`T10-CONFIG_DERIVE_TESTING.md`、
  `T10-CONFIG_DERIVE_OPEN_QUESTIONS.md`。

### `T11-CONFIG_CHECK`

- 范围：`config check` 和配置一致性检查。
- 依赖：`T02-VOCABULARY`。
- 子任务：
  - `CFC-01` 词表检查：名称作用域、同表大小写冲突、枚举编号、未知/不支持字段的边界。
  - `CFC-02` 结构与类型：必需 section/key、类型、基本范围、生成器内部一致性；不做完整 ARES
    科学校验。
  - `CFC-03` CLI/测试：文本与 `--json` 输出、退出码 3、只读不改文件、错误可定位。
- 验收：只报告工具层能判定的问题；不运行 ARES、不复制求解器校验；JSON 输出稳定。
- 主要文件：`src/ares_tools/ares/config.py`、`cli/main.py`、`core/schemas.py`。
- 后续文档：`T11-CONFIG_CHECK_STATUS.md`、`T11-CONFIG_CHECK_TESTING.md`、`T11-CONFIG_CHECK_OPEN_QUESTIONS.md`。

### `T12-CONFIG_APPLY`

- 范围：`config apply` 顶层 section 合并。
- 依赖：`T02-VOCABULARY`、`T11-CONFIG_CHECK`。
- 子任务：
  - `CFA-01` 片段读取/转换：输入可为大写或规范小写名称和数字枚举；写出统一为大写名称和数字。
  - `CFA-02` section 身份与合并：大写与规范小写名称视为同一节（`[KPTS]`/`[kpoints]` 等价）；
    默认只追加不存在的顶层 section；嵌套/数组/inline 表明确报错并保留原文件。
  - `CFA-03` 安全写入：`ares.toml.bak` 或编号备份、临时文件原子替换、默认拒绝覆盖、
    `--replace` 替换、`--dry-run` 不写入。
  - `CFA-04` CLI/测试：注释、未知 section、原始顺序保留；规范同名 section 替换；备份编号不覆盖；
    I/O 错误退出 5。
- 验收：未触及文本保持原样；新写入内容为大写名称/数字枚举；任何失败不破坏目标文件。
- 主要文件：`src/ares_tools/ares/config.py`、`core/fs.py`、`cli/main.py`。
- 后续文档：`T12-CONFIG_APPLY_STATUS.md`、`T12-CONFIG_APPLY_TESTING.md`、
  `T12-CONFIG_APPLY_OPEN_QUESTIONS.md`。

### `T13-KPOINTS_GENERATE`

- 范围：`ares/kpoints.py`、`kpoints generate` 的明确模式和 `config check` 的 reduced 校验同步。
- 依赖：`T01-CLI_BASELINE`、`T02-VOCABULARY`、`T03-STRUCTURES`、`T11-CONFIG_CHECK`。
- 子任务：
  - `KPG-01` 手动路径解析：`--path`/`--path-file` 节点、标签可省略、连续性和相邻节点不重合；
    断开路径报错。
  - `KPG-02` 模式片段：`gamma`/`automatic`/`spacing`/`reduced`/`explicit` 的 `KMODE` 数字和
    字段：`KGRID`、`KSHIFT`、`KSPACING`、`KGEN`、`KPOINTS`。
  - `KPG-03` line 片段：`KMODE=4`、`NKPTS`（每段区间数）、`KWKPATH` 节点数组；不生成中间点。
  - `KPG-04` 校验：显式权重严格为正且总和 1、不自动归一化；shift、grid、npoints 基本范围；
    `reduced` 的 `KGEN` 为 3×3 有限非奇异矩阵、`KSHIFT` 三项有限。
  - `KPG-05` CLI/写出/测试：stdout/文件/原子写、无覆盖、模板与错误退出码。
  - `KPG-06` 配置检查同步：`config check` 在 `mode = reduced` 时校验 `generators`/`shift`，
    并补入 `T11-CONFIG_CHECK` 契约；不预先计算 IBZ 或显式权重。
- 验收：所有模式输出合法 `[KPTS]` 大写名称/数字枚举片段；路径和权重约束拒绝违规输入。
- 主要文件：`src/ares_tools/ares/kpoints.py`、`ares/config.py`、`ares/structures.py`、
  `core/fs.py`、`cli/main.py`。
- 后续文档：`T13-KPOINTS_GENERATE_STATUS.md`、`T13-KPOINTS_GENERATE_TESTING.md`、
  `T13-KPOINTS_GENERATE_OPEN_QUESTIONS.md`。

### `T14-KPOINTS_AUTO`

- 范围：`kpoints generate --auto-path` 的 ASE 自动路径，覆盖非磁 1D/2D/3D 晶体。
- 依赖：`T13-KPOINTS_GENERATE`、`T03-STRUCTURES`、ASE（基础依赖）。
- 子任务：
  - `KPA-01` 依赖边界：ASE 在自动路径分支导入；不直接导入 `spglib`；不保留 seekpath
    extra 或可选依赖退出码。
  - `KPA-02` 结构转换：把 ares.cell 的 Å 晶格和坐标转为 ASE `Cell`；记录 `--pbc`。
  - `KPA-03` 维度支持：`--pbc X Y Z` 显式选择周期方向；支持 1D/2D/3D；磁空间群不处理；
    不做 primitive/standardized cell 转换。
  - `KPA-04` 路径输出：`KMODE=4`、`NKPTS`、`KWKPATH`；ASE 默认路径含逗号分隔多段时采用
    第一段并打印警告，不拼接断点。
  - `KPA-05` 测试：1D/2D/3D 路径、`--pbc`、多段警告、无 `spglib` 直接导入。
- 验收：1D/2D/3D 自动路径输出合法片段；不拼接断点；所有警告可见；不依赖 optional extra。
- 主要文件：`src/ares_tools/ares/kpoints.py`、`core/errors.py`、`cli/main.py`。
- 后续文档：`T14-KPOINTS_AUTO_STATUS.md`、`T14-KPOINTS_AUTO_TESTING.md`、
  `T14-KPOINTS_AUTO_OPEN_QUESTIONS.md`。

## M4：硬化、CI 与发布

### `T15-CI_MATRIX`

- 依赖：M1–M3 的主要功能已完成。
- 子任务：
  - `CI-01` 决定 OQ-07：确认最低 Python 版本和支持矩阵，更新 `pyproject.toml`、`DEVELOPMENT.md`。
  - `CI-02` GitHub Actions：在 `.github/workflows/` 添加测试和 lint 工作流（多 Python 版本）。
  - `CI-03` 覆盖：`pytest`、`ruff check`、`ruff format --check` 和基础安装（含 ASE 与
    matplotlib）。
  - `CI-04` 记录：CI 配置、命令和失败排查；OQ-07 关闭。
- 验收：目标矩阵全部通过；基础安装直接运行完整测试。

### `T16-SCHEMA_HARDENING`

- 子任务：
  - `SCH-01` 夹具补齐：为报告、eigen/bands、DOS/PDOS、optics 收集小型真实 ARES 输出并记录来源。
  - `SCH-02` 负例：缺字段、坏行、错误列数、不支持 schema、legacy/未知字段的处理。
  - `SCH-03` 打包/安装：基础包 wheel/sdist 安装测试，CLI 入口点检查。
  - `SCH-04` 文稿同步：测试矩阵、来源、覆盖缺口和设计/架构一致性复核。
- 验收：所有解析器契约有正/负例证据；不存在未记录的成功路径。

### `T17-DOCS_GUIDES`

- 子任务：
  - `DOC-01` 更新用户 README/使用指南：安装、基础依赖、命令示例、输入/输出示例和限制。
  - `DOC-02` 发布说明与兼容范围：版本号、ARES 格式兼容、变更/弃用规则。
  - `DOC-03` 文档索引：`docs/README.md`、本文件、路线图与链接检查。
- 验收：PyPI README 可读；用户能按指南完成常见输入生成、检查和提取。

### `T18-RELEASE_AUTOMATION`

- 子任务：
  - `REL-01` 发布检查清单：版本、测试、lint、build、twine check、工作树状态。
  - `REL-02` 构建验证：`python -m build`、sdist/wheel 内容、许可证和元数据。
  - `REL-03` 发布流程：先 TestPyPI 和干净环境安装验证，再正式 PyPI；版本不覆盖。
  - `REL-04`（可选）Trusted Publishing/GitHub Actions；不把 token 提交进仓库。
- 验收：干净环境可从发布索引安装并导入；发布步骤可复现。

### `T19-FINAL_ACCEPTANCE`

- 子任务：
  - `ACC-01` 按设计第 11 节阶段 1 和本文件逐项审计 M1–M3 的验收。
  - `ACC-02` 全量测试、lint、打包、CLI 非 TTY/stdout/退出码和依赖安装行为。
  - `ACC-03` 检查设计/架构/指南/任务记录与代码一致，清理未决问题。
  - `ACC-04` 决定是否发布 `1.0.0`；阶段 2 工作另行排期。
- 验收：每个验收行有证据；无阻塞 OQ；工作树干净；发布决策有记录。

## M5：后续输入扩展（T21–T24，已完成）

这组任务面向阶段 1 之后的输入生成扩展；不改变已完成的 M1–M4 范围，也不表示当前已发布
版本已经支持这些能力。

### `T21-LATTICE_EDIT`

- 范围：`ares/structures.py` 的 `ares.cell` 写回；结构/晶格编辑操作；`cli/main.py` 与
  `cli/menu.py` 的入口；`ares/config.py` 中 vc-relax 的晶格自由度选项。
- 依赖：`T02-VOCABULARY`、`T03-STRUCTURES`、`T09-CONFIG_INIT`、`T10-CONFIG_DERIVE`、
  `T20-INTERACTIVE_MENU`。
- 不做：运行 ARES、任意晶格旋转/重构、CIF/POSCAR 输出、Wannier。ASE 只作为几何辅助；
  `ares.cell` 写回、物种标签和逐轴移动标志由本包维护。
- 子任务：
  - `LATT-01` 写回：按 ARES `.cell` 格式写出标题、`1.0` 缩放、Å 晶格、物种标签和计数、
    `Direct` 分数坐标、可选逐轴移动标志；保留原子顺序和物种分组；原子写入、默认拒绝覆盖，
    明确 `--force` 语义。
  - `LATT-02` 超胞：整数倍超胞，保持物种分组顺序、坐标和逐轴移动标志。
  - `LATT-03` 固定原子：1-based 全局原子编号/范围选择，支持 `x`/`y`/`z` 任意方向组合，
    默认固定 `xyz`；未选中的原子和未选中的轴保持原标志。
  - `LATT-04` 真空层：沿第三晶格矢量（c 轴）在两侧增加指定厚度真空，并把原子居中；
    默认厚度按每侧 Å 计，文档和输出中明确单位与含义。
  - `LATT-05` z 轴居中：`align-z` 表示二维材料沿 c 轴居中，不旋转晶格、不改变晶胞；
    不改原子顺序和运动标志。
  - `LATT-06` vc-relax 晶格约束：`config init`、`config derive` 的 vc-relax 目标和菜单支持
    `cell_dofree`（`all`/`x`/`y`/`z`/`xy`/`xz`/`yz`/`xyz`/`shape`/`volume`/`2dxy`），使用
    vocabulary 枚举并在生成 TOML 中写出数字编号；非 vc-relax 目标拒绝该选项。
  - `LATT-07` 入口与测试：`structure supercell`、`structure fix`、`structure vacuum`、
    `structure align-z` 的 CLI 和菜单表单；几何往返、方向组合、居中、真空、覆盖保护和
    vc-relax 配置测试。
- 验收：写回后可重新解析并保持几何、物种顺序和逐轴标志；超胞、固定原子方向组合、真空、
  align-z 结果正确；写回不静默覆盖；vc-relax 的 `CELLDOF` 通过 CLI 和菜单均可设置。
- 主要文件：`src/ares_tools/ares/structures.py`、结构编辑模块、`src/ares_tools/ares/config.py`、
  `src/ares_tools/cli/main.py`、`src/ares_tools/cli/menu.py`。
- 后续文档：`T21-LATTICE_EDIT_STATUS.md`、`T21-LATTICE_EDIT_TESTING.md`、
  `T21-LATTICE_EDIT_OPEN_QUESTIONS.md`。

### `T22-OPTICS_INPUT`

- 范围：`config derive --task optics` 的直接光学输入参数、菜单输入和 fragment 兼容。
- 依赖：`T02-VOCABULARY`、`T10-CONFIG_DERIVE`、`T20-INTERACTIVE_MENU`。
- 不做：光学结果提取/绘图（仍按 `T07`/`T08` 跳过）；不重算介电函数；不把 optics 加入
  必须是自包含任务的 `config init`。
- 子任务：
  - `OPTI-01` 输入契约：按 ARES 输入规范支持 `[OPT]` 的 `omega_max`、`npoints`、
    `broadening`，能量和展宽使用 Hartree；拒绝旧 eV 字段和不合法范围。
  - `OPTI-02` CLI：`config derive --task optics` 支持直接参数，并继续支持 `--optics-file`
    片段；直接参数和片段互斥，非 optics 目标任务拒绝。
  - `OPTI-03` 菜单：Create from existing config 在目标为 optics 时提供直接参数或片段输入。
  - `OPTI-04` 测试：生成字段/单位、默认值、片段替换、互斥冲突、非 optics 拒绝。
- 验收：不写 optics fragment 也能生成合法 `[OPT]` 输入；原有 fragment 方式保持可用；
  optics 输入不改变固定势任务必须基于 SCF 源的约束。
- 主要文件：`src/ares_tools/ares/config.py`、`src/ares_tools/ares/vocabulary.py`、
  `src/ares_tools/cli/main.py`、`src/ares_tools/cli/menu.py`。
- 后续文档：`T22-OPTICS_INPUT_STATUS.md`、`T22-OPTICS_INPUT_TESTING.md`、
  `T22-OPTICS_INPUT_OPEN_QUESTIONS.md`。

### `T23-PAO_PROJECTION`

- 范围：主 `ares` 程序在 SCF/NSCF 之后的 PAO 投影/模型组装和 ACBN0/EACBN0 迭代求 U/V
  所需输入生成；补齐 `[PAO]` 词表和相应枚举/校验。
- 依赖：`T02-VOCABULARY`、`T10-CONFIG_DERIVE`、`T20-INTERACTIVE_MENU`。
- 不做：PAO 性质计算（包括 PAO optics、transport、DOS/H(k)）和独立 `ares-pao` 性质输入
  （均由 T24 单独实现）；不运行 ARES；不解析 PAO 输出/不绘图。
- 子任务：
  - `PAO-01` 词表：按 ARES 输入规范补齐 `[PAO]` 及投影、ACBN0/EACBN0、restart、配对文件、
    cutoff、mixing、迭代上限等所需名称和枚举；生成继续使用大写名称/数字枚举。
  - `PAO-02` SCF 后投影：从匹配 SCF 配置生成 PAO 投影/模型输入，保留源态参数和波函数/
    本征值所需输出约束，设置主程序侧的 PAO 任务入口。
  - `PAO-03` NSCF 后投影：支持把 `[PAO]` 投影块加入匹配 NSCF 输入或在 NSCF 完成后生成
    对应 PAO 输入；源 `disk_io="none"` 拒绝；NSCF 附加路径不继承源 `[OUT]` 禁用，目标 `[OUT]`
    基础显式保留 ARES 组装需要的 `SAVEWFC`/`SAVEEIG`。
  - `PAO-04` U/V 迭代：支持 ACBN0/EACBN0 的迭代参数、restart、配对文件/搜索截断，
    区分投影组装与迭代求参的输入；不生成 `ares-pao` 性质入口。
  - `PAO-05` CLI/菜单/测试：SCF/NSCF 两种来源、U/V 参数组合、固定势源约束、非法输出
    开关拒绝和与 T24 性质计算的隔离测试。
- 验收：能从 SCF/NSCF 源生成合法主程序 PAO 输入，投影路径和 U/V 迭代路径可区分；
  不把独立 `ares-pao` 性质输入混入本任务。
- 主要文件：`src/ares_tools/ares/vocabulary.py`、`src/ares_tools/ares/config.py`、
  PAO 输入模块、`src/ares_tools/cli/main.py`、`src/ares_tools/cli/menu.py`。
- 后续文档：`T23-PAO_PROJECTION_STATUS.md`、`T23-PAO_PROJECTION_TESTING.md`、
  `T23-PAO_PROJECTION_OPEN_QUESTIONS.md`。

### `T24-PAO_PROPERTIES`

- 状态：已完成（R2）。
- 范围：PAO 投影、U/V 迭代求解、性质计算三阶段的输入生成；`properties` 从已有 PAO
  投影输入生成独立 `ares-pao` 性质输入。
- 依赖：`T02-VOCABULARY`、`T10-CONFIG_DERIVE`、`T20-INTERACTIVE_MENU`、
  `T23-PAO_PROJECTION`（共享 PAO 词表和输入模型）。
- 不做：SCF/NSCF 投影、ACBN0/EACBN0 迭代求 U/V（T23）、运行 `ares-pao`、解析 PAO 结果。
- 子任务：
  - `PAOP-01` 性质输入契约：PAO optics、transport、DOS/H(k) 等性质计算字段和单位按 ARES
    输入规范；不把 ARES 原生 optics 字段混入 PAO。
  - `PAOP-02` 性质契约：`properties` 生成独立 `ares-pao` 输入（T41 后不写模式键）；
    不包含 SCF/NSCF 计算和投影步骤；要求至少一个 PAO 性质任务。
  - `PAOP-03` 入口与隔离：提供 `pao projection`、`pao uv`、`pao properties` 三个直接入口，
    所有 PAO 设置使用直接选项；`properties` 必须读取 projection 输入。
  - `PAOP-04` 测试：PAO 性质字段、ares-pao 目标、无 SCF/NSCF、性质任务约束、与 T23
    输入的隔离。
- 验收：PAO optics/transport/DOS/H(k) 等性质输入与 ARES 原生 optics 分开；独立 `ares-pao`
  输入可单独生成和识别；不产生 SCF/NSCF 侧任务；主程序不承担投影之后的性质计算。
- 主要文件：`src/ares_tools/ares/config.py`、`src/ares_tools/ares/pao.py`、
  `src/ares_tools/cli/main.py`、`src/ares_tools/cli/menu.py`。
- 后续文档：`T24-PAO_PROPERTIES_STATUS.md`、`T24-PAO_PROPERTIES_TESTING.md`、
  `T24-PAO_PROPERTIES_OPEN_QUESTIONS.md`。

### `T25-NSCF_INPUT`

- 状态：已完成（R1）。
- 范围：把 NSCF/bands/DOS/PDOS/optics 的固定势输入生成合并为顶层 `arestools nscf`
  命令和菜单第二项；菜单第 1/2 项改名为 SCF/relax input generation 与 NSCF / PAO input generation；
  删除 `config derive` CLI/菜单入口。
- 依赖：`T10-CONFIG_DERIVE`、`T20-INTERACTIVE_MENU`、`T23-PAO_PROJECTION`。
- 不做：运行 ARES、解析结果、改变 config init/check/apply、保留 `config derive` 兼容。
- 验收：五种 calculation 的 `nscf` 命令和状态化菜单表单可用；optics 是独立 fixed-potential
  任务而非 SCF/NSCF 开关；原 NSCF 约束和 PAO 附加保持。

### `T26-PYTHON_INPUT_API`

- 状态：已完成（R1）。
- 范围：新增 `AresInput`，把现有配置模板、ARES 词表和配置写出包装成可脚本操作的 Python
  输入对象；支持读取/修改任意当前词表内的参数，自动创建缺失块，追加列表/表数组条目，并
  按 ARES 大写名称、数字枚举和布尔写法输出。
- 依赖：`T02-VOCABULARY`、`T09-CONFIG_INIT`、`T10-CONFIG_DERIVE`、`T23-PAO_PROJECTION`、
  `T24-PAO_PROPERTIES`。
- 不做：不运行 ARES；不新增 CLI 子命令；不替代 ARES 自己的完整输入检查；不改变现有
  `build_*`/CLI 行为。
- 验收：可以从 init/derived/PAO 性质模板或现有文件创建对象；修改参数后缺少的块自动补上；
  枚举、布尔、大小写和 TOML 输出规范；写入前可做本地检查；`get`/`set`/`append`/`remove`
  路径行为清晰；README 提供开发者文档入口，新增专门的 Python 输入 API 指南。
- 主要文件：`src/ares_tools/ares/input.py`、`src/ares_tools/ares/config.py`、
  `src/ares_tools/__init__.py`、`docs/guides/PYTHON_API.md`、README、PyPI 说明和使用指南。
- 后续文档：`T26-PYTHON_INPUT_API_STATUS.md`、`T26-PYTHON_INPUT_API_TESTING.md`、
  `T26-PYTHON_INPUT_API_OPEN_QUESTIONS.md`。

### `T27-PAO_STAGE_SYNC`

- 状态：已完成（R1）。
- 范围：把 PAO 阶段规则和允许组合同步到 ARES2026 当前实现：`pao_sparse` 可在
  files 阶段使用；`pao_hrs_full_fft` 和模型变换计入 standalone post-processing；
  projection/U-V 拒绝这些设置。
- 依赖：`T23-PAO_PROJECTION`、`T24-PAO_PROPERTIES`、`T26-PYTHON_INPUT_API`。
- 不做：不增加字段/别名/默认值；不增加 CLI/菜单参数；不复制 ARES 的完整
  `PaoConfig` 校验；不实现 PAO 结果解析或执行。
- 验收：`pao_sparse`、`pao_hrs_full_fft` 和非默认模型变换可作为 files 模式触发；
  默认模型变换不触发；projection/U-V 拒绝 standalone post-processing；现有测试保持。
- 主要文件：`src/ares_tools/ares/pao.py`、`tests/test_pao_properties.py`。
- 后续文档：`T27-PAO_STAGE_SYNC_STATUS.md`、`T27-PAO_STAGE_SYNC_TESTING.md`、
  `T27-PAO_STAGE_SYNC_OPEN_QUESTIONS.md`。

### `T28-NSCF_KPOINT_RULES`

- 状态：已完成（R1）。
- 范围：`nscf` k 点模式规则修正；`bands` 保留 line/explicit；`dos`/`pdos`/`optics`
  任意模式，line 只给 warning；同步 CLI help、菜单和 `config check`。
- 依赖：`T25-NSCF_INPUT`。
- 不做：不改变 `config init` 的 k 点规则；不增加新 k 点模式；不改变 optics/nscf 的输出语义。
- 验收：`nscf --task nscf --kpoints gamma|automatic|...` 可生成；`bands` 仍限制；
  `dos`/`pdos`/`optics` 的 line 模式只给 warning；测试和 Ruff 通过。
- 主要文件：`src/ares_tools/ares/config.py`、`src/ares_tools/cli/main.py`、
  `src/ares_tools/cli/menu.py`、`tests/test_config_derive.py`、`tests/test_nscf_input.py`、
  `tests/test_config_check.py`、`tests/test_cli.py`。
- 后续文档：`T28-NSCF_KPOINT_RULES_STATUS.md`、`T28-NSCF_KPOINT_RULES_TESTING.md`、
  `T28-NSCF_KPOINT_RULES_OPEN_QUESTIONS.md`。

### `T29-TOML_RENDERING`

- 状态：已完成（R1）。
- 范围：双层数组多行化；`config init`、`nscf` 派生配置和 `kpoints generate` 共用 TOML
  渲染器；补 `[OPT]` 和派生基础字段注释。
- 依赖：`T09-CONFIG_INIT`、`T13-KPOINTS_GENERATE`、`T22-OPTICS_INPUT`。
- 不做：不补全所有字段注释；不改变 `config apply` 的文本保留；不改变 TOML 值/单位。
- 验收：k 点片段双层数组多行且可解析；optics 字段全部有注释；`config init` 注释保持；
  Ruff 和全量测试通过。
- 主要文件：`src/ares_tools/core/toml_render.py`、`src/ares_tools/ares/config.py`、
  `src/ares_tools/ares/kpoints.py`、`tests/test_kpoints_cli.py`、
  `tests/test_nscf_input.py`。
- 后续文档：`T29-TOML_RENDERING_STATUS.md`、`T29-TOML_RENDERING_TESTING.md`、
  `T29-TOML_RENDERING_OPEN_QUESTIONS.md`。

### `T30-CONFIG_INIT_OUTPUT`

- 状态：已完成（R1）。
- 范围：`config init` 省略 `-o` 时写 `<task>.toml`；菜单默认输出和等价命令同步；
  README/USAGE/Python 示例统一使用 `scf.toml`。
- 依赖：`T09-CONFIG_INIT`。
- 不做：不改变 `config check`/`inspect` 的默认文件；不改变显式 `-o` 和覆盖语义。
- 验收：SCF 默认写 `scf.toml`，其他任务写对应任务名；菜单默认随任务变化；文档和测试一致。
- 主要文件：`src/ares_tools/cli/main.py`、`src/ares_tools/cli/menu.py`、README、USAGE、
  `tests/test_config_init_cli.py`、`tests/test_cli.py`。
- 后续文档：`T30-CONFIG_INIT_OUTPUT_STATUS.md`、`T30-CONFIG_INIT_OUTPUT_TESTING.md`、
  `T30-CONFIG_INIT_OUTPUT_OPEN_QUESTIONS.md`。

### `T31-NOTE_SEVERITY`

- 状态：已完成（R1）。
- 范围：`ase_auto_path` 的断开段/PBC 说明改为 note；CLI 使用 `arestools: note:`；菜单显示
  `*** NOTE`，不生成 warning HINT，不改变确认默认值。
- 依赖：`T14-KPOINTS_AUTO`、`T20-INTERACTIVE_MENU`。
- 不做：不把 `no --nbnd`、源 `[OUT]` 不继承等其他提示降为 note。
- 验收：k 点自动路径说明用 note；仅 note 时确认仍为 `[Y/n]`；warning 行为不变。
- 主要文件：`src/ares_tools/ares/kpoints.py`、`src/ares_tools/cli/main.py`、
  `src/ares_tools/cli/menu.py`、`tests/test_kpoints_auto_cli.py`、`tests/test_cli.py`。
- 后续文档：`T31-NOTE_SEVERITY_STATUS.md`、`T31-NOTE_SEVERITY_TESTING.md`、
  `T31-NOTE_SEVERITY_OPEN_QUESTIONS.md`。

### `T32-PLOT_AXES`

- 状态：已完成（R1）。
- 范围：能带图横轴高对称点刻度和 `0..max(path_coordinate)`、纵轴 `E - E_F`；DOS/PDOS
  纵轴从 0 或 0 上下镜像；DOS/PDOS Fermi 线改为竖直。
- 依赖：`T05-EXTRACT_BANDS`、`T06-EXTRACT_DOS`、`T08-PLOTTING`。
- 不做：不改变能量窗筛选、单位、通道顺序、导出数据和图片格式。
- 验收：能带横轴/纵轴属性、无自旋和有自旋 DOS/PDOS 轴范围、Fermi 线方向；现有 CLI
  与绘图测试保持。
- 主要文件：`src/ares_tools/plotting/bands.py`、`src/ares_tools/plotting/dos.py`、
  `tests/test_plotting.py`、`tests/test_plot_cli.py`。
- 后续文档：`T32-PLOT_AXES_STATUS.md`、`T32-PLOT_AXES_TESTING.md`、
  `T32-PLOT_AXES_OPEN_QUESTIONS.md`。

### `T33-PLOT_WINDOW`

- 状态：已完成（R1）。
- 范围：`bands plot` 可选 `--energy-window MIN MAX`；默认不设置，只设置 y 轴显示范围，
  不过滤数据；不增加 `--energy-unit`。
- 依赖：`T08-PLOTTING`、`T32-PLOT_AXES`。
- 不做：不设置默认窗口，不改变 DOS 窗口，不增加展宽/平滑/样式参数。
- 验收：不传窗口保持全范围；合法窗口只改变 y 轴；非法窗口报错；现有绘图测试保持。
- 主要文件：`src/ares_tools/plotting/bands.py`、`src/ares_tools/cli/main.py`、
  `tests/test_plotting.py`、`tests/test_plot_cli.py`。
- 后续文档：`T33-PLOT_WINDOW_STATUS.md`、`T33-PLOT_WINDOW_TESTING.md`、
  `T33-PLOT_WINDOW_OPEN_QUESTIONS.md`。

### `T34-SCALAR_FERMI`

- 状态：已完成（R1）。
- 范围：能带图使用标量 `E_F` 平移同一坐标轴内的所有自旋曲线；DOS/PDOS 使用标量目标/源 Fermi，只画
  一条竖直参考线；bands 文件无标量字段时使用 up/down 平均。
- 依赖：`T08-PLOTTING`、`T32-PLOT_AXES`。
- 不做：不改变解析/导出中的自旋 Fermi 字段，不改变能量窗口和自旋布局。
- 验收：自旋能带共享同一标量 E_F；自旋 DOS/PDOS 只有一条 Fermi 线；现有测试保持。
- 主要文件：`src/ares_tools/plotting/bands.py`、`src/ares_tools/plotting/dos.py`、
  `tests/test_plotting.py`。
- 后续文档：`T34-SCALAR_FERMI_STATUS.md`、`T34-SCALAR_FERMI_TESTING.md`、
  `T34-SCALAR_FERMI_OPEN_QUESTIONS.md`。

### `T35-WIDE_EXPORT`

- 状态：已完成（R1）。
- 范围：`bands extract`/`dos extract` 增加 `--wide` 和 `--relative-to-fermi`；能带输出
  `kline,band1,...`，DOS 输出 `energy_ev,dos` 或通道宽表；方便直接导入 Origin。
- 依赖：`T05-EXTRACT_BANDS`、`T06-EXTRACT_DOS`、`T34-SCALAR_FERMI`。
- 不做：不改变长表输出和现有筛选；不做原子/轨道聚合、展宽或平滑。
- 验收：能带/DOS/PDOS 宽表列正确，自旋列可区分，窄表/宽表均通过测试。
- 主要文件：`src/ares_tools/results/bands.py`、`src/ares_tools/results/dos.py`、
  `src/ares_tools/cli/main.py`、`src/ares_tools/core/export.py`、测试。
- 后续文档：`T35-WIDE_EXPORT_STATUS.md`、`T35-WIDE_EXPORT_TESTING.md`、
  `T35-WIDE_EXPORT_OPEN_QUESTIONS.md`。

### `T36-ARTIFACT_LOOKUP`

- 状态：已完成（R1）。
- 范围：所有现有能带/DOS 提取和绘图命令统一使用共享 resolver：输入配置 outdir/prefix
  优先，报告缺失时按规范文件名，只给 outdir 搜索时多 prefix 报错，`--file` 最后兜底。
- 依赖：`T04-INSPECT`、`T05-EXTRACT_BANDS`、`T06-EXTRACT_DOS`、`T08-PLOTTING`。
- 不做：`inspect` 改为扫描；解析 `.log`；新建投影能带或光学后处理命令；改变科学数据解析。
- 验收：报告缺失自动查找、outdir 唯一 prefix 搜索、多 prefix 报错、绘图命令复用规则、
  `--file` 无配置仍可用。
- 主要文件：`src/ares_tools/ares/artifacts.py`、`src/ares_tools/cli/main.py`、
  `tests/test_bands_cli.py`、`tests/test_dos_cli.py`、`tests/test_plot_cli.py`。
- 后续文档：`T36-ARTIFACT_LOOKUP_STATUS.md`、`T36-ARTIFACT_LOOKUP_TESTING.md`、
  `T36-ARTIFACT_LOOKUP_OPEN_QUESTIONS.md`。

### `T37-EXTENDED_POSTPROCESS`

- 状态：已完成。
- 范围：原生 ARES `.optics.dat` 的 `optics extract/plot`；`ares-pao` 文本结果的
  `pao extract/plot`；ARES-EPC 文本/YAML 结果的 `epc extract/plot`。
- 依赖：`T05-EXTRACT_BANDS`、`T06-EXTRACT_DOS`、`T08-PLOTTING`、`T35-WIDE_EXPORT`、
  `T36-ARTIFACT_LOOKUP`。
- 不做：运行 ARES/`ares-pao`/`ares-epc`；读取 PAO 模型/基组表、WFC 或 EPC HDF5；
  重算物理量；不改现有能带/DOS 命令。
- 阶段：R1 原生光学；R2 PAO 文本结果；R3 EPC 文本/YAML；R4 菜单和其余绘图。
- 主要文件（计划）：`results/optics.py`、`results/pao.py`、`results/epc.py`、
  `results/_common.py`、`plotting/optics.py`、`plotting/pao.py`、`plotting/epc.py`、
  `cli/commands/results.py`、测试。
- 后续文档：`T37-EXTENDED_POSTPROCESS_STATUS.md`、
  `T37-EXTENDED_POSTPROCESS_TESTING.md`、`T37-EXTENDED_POSTPROCESS_OPEN_QUESTIONS.md`。

### `T38-EPC_INPUT`

- 状态：已完成（R1 CLI/输入模型，R2 一级菜单）。
- 范围：`ares/epc.py` 的 89 键清单、`EpcInput`（加载/模板生成/类型化修改/写出）、功能
  默认值和 `build_epc_input`；`epc input` CLI；顶层 `ARES-EPC input generation` 菜单；
  从 ARES TOML 源生成 `phonon`/`elph` 输入，支持 `superconductor` 无源输入。
- 依赖：`T09-CONFIG_INIT`、`T25-NSCF_INPUT`、`T20-INTERACTIVE_MENU`。
- 不做：运行 ARES-EPC；支持 VASP/QE/ACNN 源；完整复制逐键默认值和完整科学校验；
  修改 EPC 结果后处理。
- 主要文件：`src/ares_tools/ares/epc.py`、`src/ares_tools/cli/parser.py`、
  `src/ares_tools/cli/commands/inputs.py`、`src/ares_tools/cli/menu/actions_epc.py`、
  `tests/test_epc_input.py`、`tests/test_epc_input_menu.py`。
- 后续文档：`T38-EPC_INPUT_STATUS.md`、`T38-EPC_INPUT_TESTING.md`、
  `T38-EPC_INPUT_OPEN_QUESTIONS.md`。

### `T39-PAO_PLOTS`

- 状态：已完成。
- 范围：`plotting/pao.py`、PAO 结果按类型分派、现有 `pao plot` 四类迁移、其余 PAO
  结果家族绘图、参数化表和注册表。
- 依赖：`T37-EXTENDED_POSTPROCESS`、`T38-EPC_INPUT`。
- 不做：运行 `ares-pao`、读取 PAO 模型、增加依赖、改 PAO schema/提取语义。
- 主要文件：`src/ares_tools/plotting/pao.py`、`src/ares_tools/results/pao.py`、
  `src/ares_tools/cli/commands/results.py`、`tests/test_pao*.py`。
- 后续文档：`T39-PAO_PLOTS_STATUS.md`、`T39-PAO_PLOTS_TESTING.md`、
  `T39-PAO_PLOTS_OPEN_QUESTIONS.md`。

### `T40-FRAMEWORK_REFRESH`

- 状态：已完成。
- 范围：菜单表述和文档、EPC 输入路径/默认值、`cli/main.py` 和 `cli/menu.py` 纯拆分、
  功能审计。
- 依赖：`T20-INTERACTIVE_MENU`、`T25-NSCF_INPUT`、`T37-EXTENDED_POSTPROCESS`、
  `T38-EPC_INPUT`。
- 不做：夹带新功能；改变 CLI 语义；重构中修改测试断言。
- 主要文件：`src/ares_tools/cli/main.py`、`src/ares_tools/cli/parser.py`、
  `src/ares_tools/cli/options.py`、`src/ares_tools/cli/commands/`、
  `src/ares_tools/cli/menu/`、`tests/test_cli.py`、相关文档。
- 后续文档：`T40-FRAMEWORK_REFRESH_STATUS.md`、`T40-FRAMEWORK_REFRESH_TESTING.md`、
  `T40-FRAMEWORK_REFRESH_OPEN_QUESTIONS.md`。

### `T41-ARES_IO_SYNC`

- 状态：已完成（R1–R3）。
- 范围：对齐 ARES2026 的 PAO 入口/阶段规则、删除 `pao_mode`/`pao_output`、FFT 并行输入、
  输入路径解析和新输出文本/产物识别。
- 依赖：`T23-PAO_PROJECTION`、`T24-PAO_PROPERTIES`、`T27-PAO_STAGE_SYNC`、
  `T37-EXTENDED_POSTPROCESS`。
- 不做：最小/分层 PAO 输入、FFT 拓扑校验、其他电子任务的 `--attach-pao`、运行 ARES、
  新的 PAO 数据模型解析。
- 主要文件：`src/ares_tools/ares/vocabulary.py`、`src/ares_tools/ares/pao.py`、
  `src/ares_tools/ares/config.py`、`src/ares_tools/ares/artifacts.py`、
  `src/ares_tools/results/bands.py`、`src/ares_tools/results/pao.py`、测试。
- 设计：[T41-ARES_IO_SYNC](T41_ARES_IO_SYNC.md)。
- 后续文档：`T41-ARES_IO_SYNC_STATUS.md`、`T41-ARES_IO_SYNC_TESTING.md`、
  `T41-ARES_IO_SYNC_OPEN_QUESTIONS.md`。

### `T42-INPUT_DRIVEN_MENUS`

- 状态：已完成（R1–R5）。
- 范围：菜单读取 ARES/ARES-EPC 输入后解析计算状态；按输入打开的功能限制原生、
  `ares-pao`、ARES-EPC 后处理 kind；数字多选和一次处理多个 kind；生成表单从源回填可编辑
  设置；多 kind CLI 输出规则。
- 依赖：`T05-EXTRACT_BANDS`、`T06-EXTRACT_DOS`、`T23-PAO_PROJECTION`、
  `T24-PAO_PROPERTIES`、`T25-NSCF_INPUT`、`T26-PYTHON_INPUT_API`、
  `T37-EXTENDED_POSTPROCESS`、`T39-PAO_PLOTS`、`T41-ARES_IO_SYNC`。
- 不做：最小 `ares-pao` 输入生成（T43-PAO_MINIMAL_INPUT）、新结果 kind、运行 ARES、
  完整科学校验、`.log` 科学数据解析。
- 主要文件：新增 `src/ares_tools/ares/input_state.py`、`ares/postprocess.py`；
  `cli/parser.py`、`cli/commands/results.py`、`cli/menu/actions_results.py`、
  `actions_nscf.py`、`actions_pao.py`、`actions_epc.py`、`state.py`、`engine.py`；测试。
- 设计：[T42-INPUT_DRIVEN_MENUS](T42_INPUT_DRIVEN_MENUS.md)。
- 后续文档：`T42-INPUT_DRIVEN_MENUS_STATUS.md`、`T42-INPUT_DRIVEN_MENUS_TESTING.md`、
  `T42-INPUT_DRIVEN_MENUS_OPEN_QUESTIONS.md`。

### `T44-EPC_V1_SYNC`

- 状态：进行中（R1）。
- 范围：同步 ARES-EPC v1.0.0 的 88 键注册表、改名/删除/新增键、生成默认值和字段注释；
  解析统一后的 `artifact: sc_tc` 超导结果并用 `method` 区分 MAD/McMillan。
- 依赖：`T37-EXTENDED_POSTPROCESS`、`T38-EPC_INPUT`。
- 不做：运行 ARES-EPC；新增内部工作流 YAML/DAT 结果类型；读取 HDF5；保留预发布旧键和
  旧 `sc_mad_tc`/`sc_mcmillan_tc` artifact 兼容层。
- 主要文件：`src/ares_tools/ares/epc.py`、`src/ares_tools/ares/input_comments.py`、
  `src/ares_tools/results/epc.py`、`tests/test_epc_input.py`、`tests/test_epc.py`、EPC 夹具。
- 设计：[T44-EPC_V1_SYNC](T44_EPC_V1_SYNC.md)。
- 后续文档：`T44-EPC_V1_SYNC_STATUS.md`、`T44-EPC_V1_SYNC_TESTING.md`、
  `T44-EPC_V1_SYNC_OPEN_QUESTIONS.md`。

## 当前下一步

`T18-RELEASE_AUTOMATION`、`T19-FINAL_ACCEPTANCE` 尚未开始；`T21-LATTICE_EDIT`、
`T23-PAO_PROJECTION`、`T24-PAO_PROPERTIES`、`T25-NSCF_INPUT`、`T26-PYTHON_INPUT_API`、
`T27-PAO_STAGE_SYNC`、`T28-NSCF_KPOINT_RULES`、`T29-TOML_RENDERING`、
`T30-CONFIG_INIT_OUTPUT`、`T31-NOTE_SEVERITY`、`T32-PLOT_AXES` 已完成；
`T33-PLOT_WINDOW`、`T34-SCALAR_FERMI`、`T35-WIDE_EXPORT`、`T36-ARTIFACT_LOOKUP` 已完成。
`T37-EXTENDED_POSTPROCESS` 的 R1–R4 已完成。`T38-EPC_INPUT` 已完成 ARES-EPC 控制输入
生成和一级菜单；`T39-PAO_PLOTS` 已完成
PAO 类型化绘图；`T40-FRAMEWORK_REFRESH` 已完成菜单/文档、EPC 规范、CLI/menu 拆分和
功能审计；`T41-ARES_IO_SYNC` 已完成 ARES2026 输入输出同步；`T42-INPUT_DRIVEN_MENUS`
已完成输入状态解析、结果多选和生成表单回填；`T43-PAO_MINIMAL_INPUT` 已完成最小
`ares-pao` 性质输入和输出保护；`T44-EPC_V1_SYNC` 正在进行 ARES-EPC v1.0.0 同步。
每个任务开始时先创建三件套
R0 文档，再修改生产代码。

## 不在本拆分内

阶段 2 的更多任务模板、完整数据筛选/绘图参数、1D/2D 扩展、磁空间群路径、Wannier、
WFC/aresbin、PAW、EBS/TDM 等，按设计第 2.2 节和第 11 节另行评估，不进入当前 M1–M4
子任务；PAO 输入生成已拆为 T23/T24。
