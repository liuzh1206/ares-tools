# 项目路线图（Roadmap）

- 更新日期：2026-12-31
- 当前发布版本：`0.5.2`（PyPI）
- 依据：[设计方案](ARES_TOOLS_DESIGN.md)第 11 节、
  [软件架构](SOFTWARE_ARCHITECTURE.md)、
  [设计待确认项](../open-questions/DESIGN_OPEN_QUESTIONS.md)
- 具体子任务和依赖拆解见[任务拆分（WBS）](TASKS.md)。
- 说明：版本号是建议的发布节奏，可按实际完成情况调整；每个开发任务按
  [AI 开发流程](../AI_END_TO_END_WORKFLOW.md)建立三件套记录。

## 当前状态

| 项目 | 状态 |
| --- | --- |
| 包骨架、`src/` 布局、`pyproject.toml`、动态版本、MIT 许可 | 已完成 |
| 设计方案确认、软件架构、代码规范、项目规范、AI 流程 | 已完成 |
| ARES 词表 `ares/vocabulary.py` | `T02-VOCABULARY` 已完成 |
| ares.cell 结构读取 `ares/structures.py` | `T03-STRUCTURES` 已完成 |
| CLI 入口 | 已完成（`T01-CLI_BASELINE`） |
| 运行上下文、报告和产物检查 `ares/artifacts.py` | `T04-INSPECT` 已完成 |
| 结果科学数据解析与绘图 | `T05-EXTRACT_BANDS`、`T06-EXTRACT_DOS`、`T08-PLOTTING`（能带/DOS）已完成；`T07` 光学按用户要求跳过，光学后处理由 T37 设计接管 |
| 配置生成/派生/检查/合并、k 点生成 | `T09-CONFIG_INIT`、`T10-CONFIG_DERIVE`、`T11-CONFIG_CHECK`、`T12-CONFIG_APPLY`、`T13-KPOINTS_GENERATE`、`T14-KPOINTS_AUTO` 已完成 |
| 交互菜单 | `T20-INTERACTIVE_MENU` 已完成 |
| 后续输入扩展 | `T21-LATTICE_EDIT`、`T22-OPTICS_INPUT`、`T23-PAO_PROJECTION`、`T24-PAO_PROPERTIES`、`T25-NSCF_INPUT` 已完成 |
| Python 输入 API | `T26-PYTHON_INPUT_API` 已完成 |
| ARES2026 PAO 阶段规则 | `T27-PAO_STAGE_SYNC` 已完成 |
| NSCF k 点规则 | `T28-NSCF_KPOINT_RULES` 已完成 |
| 生成 TOML 排版 | `T29-TOML_RENDERING` 已完成 |
| config init 默认文件名 | `T30-CONFIG_INIT_OUTPUT` 已完成 |
| 自动路径说明级别 | `T31-NOTE_SEVERITY` 已完成 |
| 能带/DOS 坐标轴 | `T32-PLOT_AXES` 已完成 |
| 能带能量窗口 | `T33-PLOT_WINDOW` 已完成 |
| 绘图 Fermi 参考 | `T34-SCALAR_FERMI` 已完成 |
| Origin 宽表导出 | `T35-WIDE_EXPORT` 已完成 |
| 数据后处理输入定位 | `T36-ARTIFACT_LOOKUP` 已完成 |
| 原生光学、PAO 与 EPC 结果后处理 | `T37-EXTENDED_POSTPROCESS` R1–R4 已完成 |
| ARES-EPC 控制输入生成 | `T38-EPC_INPUT` 已完成：`epc input` 和一级菜单 |
| ARES-EPC v1.0.0 同步 | `T44-EPC_V1_SYNC` 已完成：输入键/默认值与 `sc_tc` 结果格式 |
| PAO 独立结果绘图 | `T39-PAO_PLOTS` 已完成 |
| 菜单/文档/EPC/CLI 结构刷新 | `T40-FRAMEWORK_REFRESH` 已完成 |
| ARES2026 输入输出同步 | `T41-ARES_IO_SYNC` 已完成 |
| 输入驱动的菜单与结果选择 | `T42-INPUT_DRIVEN_MENUS` 已完成 |
| 最小 `ares-pao` 性质输入 | `T43-PAO_MINIMAL_INPUT` 已完成 |
| PyPI 与 TestPyPI 发布通道 | 已打通；`0.1.0`、`0.1.1`、`0.2.0`、`0.3.0`、`0.3.1`、`0.3.2`、`0.4.0`、`0.4.1`、`0.4.2`、`0.5.0`、`0.5.1` 和 `0.5.2` 已发布 |
| 设计待确认项 | OQ-01～OQ-09 已决 |

`T44-EPC_V1_SYNC` 已完成；M3、T16、T17 和 T20 已完成；`T18-RELEASE_AUTOMATION`、
`T19-FINAL_ACCEPTANCE` 尚未开始。后续输入扩展 T21–T25 已完成，Python 输入 API T26 已完成，
PAO 阶段规则同步 T27 已完成，T37 的原生光学、PAO 文本结果、EPC 文本/YAML 后处理和
R4 已完成。T38 已增加 ARES-EPC 控制输入生成和
一级菜单；T39 已完成 PAO 类型化绘图，T40 已完成菜单/文档、EPC 规范、CLI/menu 拆分和
功能审计，T41 已完成 ARES2026 PAO 输入阶段、FFT 并行字段、路径解析和新输出格式同步；
`T42-INPUT_DRIVEN_MENUS` 已完成输入状态解析、结果选择多选和生成表单回填，
`T43-PAO_MINIMAL_INPUT` 已完成最小 `ares-pao` 性质输入的生成和输出保护，
见[任务拆分](TASKS.md)。

## 里程碑

### M0：项目基础（已完成，`0.1.0`）

- 包框架、CLI 入口占位、测试骨架。
- 设计确认、软件架构、代码规范、项目规范、AI 开发流程和本地环境。
- 建立 PyPI/TestPyPI 发布通道并发布骨架版本 `0.1.0`。

> `0.1.0` 只用于占位和验证发布流程，不是可用版本。

### M1：核心基础与 `inspect`（建议 `0.2.0`）

目标：命令可运行、ARES 配置可读、能检查一个真实运行目录。

| 任务 | 交付 | 关键验收 |
| --- | --- | --- |
| `T01-CLI_BASELINE` | argparse 子命令骨架、`--version`、最小菜单、无参数/TTY 行为、错误层级与退出码映射 | 非 TTY 不等待输入；`--version` 输出包版本和报告 schema；最小菜单 help/version/exit；退出码 0–6 可测 |
| `T02-VOCABULARY` | ARES 大写/规范小写名称、作用域和枚举永久编号的冻结词表；读取转换和写出转换 | 大写/规范小写名称+数字枚举映射到同一内部模型；同表大小写冲突、越界编号报错；生成文本一律大写名称/数字枚举 |
| `T03-STRUCTURES` | ares.cell 结构格式读取 | 真实结构夹具可读；未知格式/无效坐标明确报错；不修改结构文件 |
| `T04-INSPECT` | 运行上下文、`<prefix>.json` schema 1 解析、产物清单、文本与 `--json` 输出 | 真实 ARES 小算例夹具；报告缺失/schema 不支持时失败；不使用 `.log` |

前置要求：`T02-VOCABULARY` 维护与 ARES 输入规范等价的 Python 词表；本项目不包含 ARES 源码。

### M2：结果提取与绘图（建议 `0.3.0`）

目标：读取 ARES 科学数据文件，稳定导出 CSV/TSV/JSON 和 `.dat` 宽表，并生成基础图。

| 任务 | 交付 | 关键验收 |
| --- | --- | --- |
| `T05-EXTRACT_BANDS` | `.eigen.dat`（schema 1）和 `.bands.dat`（schema 1/2）解析、筛选与导出 | 自旋/带/能量筛选；保留 Ha/eV 双列、1-based 索引；坏行或版本不支持失败 |
| `T06-EXTRACT_DOS` | `.dos.dat`、`.pdos.dat`（schema 1）解析与导出 | 标量/自旋列、PDOS 通道标签、单位 states/eV；不重算 DOS |
| `T07-EXTRACT_OPTICS` | `.optics.dat`（schema 1，13 列）解析与导出 | 六分量实部/虚部、静态零频值；检查单位/张量顺序/归一化声明 |
| `T08-PLOTTING` | matplotlib 能带、DOS/PDOS、光学图 | 默认 `Agg` 保存；高对称点标签来自 `# node`；`--show` 显式；smoke test |

前置：M1 的 `T04-INSPECT` 和真实 ARES 夹具；`EXTRACT_*` 可拆成独立任务。

### M3：配置生成与 k 点（建议 `0.4.0`）

目标：从 `ares.cell` 生成自包含任务配置，从现有 ARES 输入生成任意目标任务（默认复制源
参数，自包含目标允许显式覆盖，固定势任务保留 SCF 源约束），合并且不改变未触及内容的 ARES
TOML，并生成合法 k 点片段；输入生成覆盖除 Wannier 外的全部 ARES 计算任务（PAO 由 T23/T24 提供）。

| 任务 | 交付 | 关键验收 |
| --- | --- | --- |
| `T09-CONFIG_INIT` | 从 `ares.cell` 生成 `scf`/`relax`/`vc-relax`/`md` 最小配置 | 使用大写名称/数字枚举；默认 `PREFIX` 从 cell 的物种/原子数派生；默认读取当前 `ares.cell`，显式 `--outdir` 时读取其最终结构；显式 `--kpoints`（模式或片段）必填；默认 `OUTDIR=out`；默认 `<LABEL>.upf`/`./` 赝势约定；显式 `DFT`/`XCBACK`/`NSPIN`/cutoff/FFT grid；可选 SOC/磁化、D3/D3M vdW、DFT+U/V；不猜非默认赝势/泛函；md 给出当前 ARES 不支持的警告 |
| `T10-CONFIG_DERIVE` | 基于现有 ARES 输入生成任意目标任务；固定势任务保留 SCF 源 | 自包含目标允许覆盖结构/赝势/XC/nspin/cutoff/FFT grid；固定势任务保持源 SCF 和源态参数；设置 `CALC`/`POTSRC`；不继承源 `[OUT]`，写目标任务 `[OUT]` 基础并补 `[SYS]`/`[ELEC]`/`[SYMMET]` 默认；移除固定势源 `FORCES`/`STRESS`；不自动增大 `NBND`；`bands`/`nscf` 缺 k 点报错；与 T09 覆盖全部非 Wannier/PAO 任务 |
| `T11-CONFIG_CHECK`、`T12-CONFIG_APPLY` | 配置检查、顶层 section 安全合并 | 备份/原子替换/拒绝覆盖/`--replace`；`[KPTS]` 与 `[kpoints]` 同名识别；不破坏注释和未触及 section |
| `T13-KPOINTS_GENERATE` | `gamma`/`automatic`/`spacing`/`reduced`/`explicit`/手动 `line` 片段 | 数字 `KMODE`；显式权重及生成矩阵校验；路径节点合法性；不自动归一化或连接断点 |
| `T14-KPOINTS_AUTO` | ASE 1D/2D/3D 自动路径 | `--pbc` 显式；ASE 多段默认取第一段并警告；不拼接断点；不依赖 optional extra |

前置：`T02-VOCABULARY`、`T03-STRUCTURES`；`T10-CONFIG_DERIVE` 依赖 `T09-CONFIG_INIT` 的配置模型（可只依赖读取层）。

### M4：硬化、CI 与发布（建议 `0.5.0` → `1.0.0` 候选）

- `T15-CI_MATRIX`：解决 OQ-07，确定支持的 Python 版本，建立最小 CI 矩阵；覆盖基础安装。
- 兼容性工作：补齐 ARES 报告/数据 schema 兼容处理和真实夹具；错误路径、非 TTY、stdout
  纯净性和打包安装测试。
- 文档与维护：用户指南、发布说明、版本兼容范围和可选的 Trusted Publishing 流程。
- 完成设计第 11 节阶段 1 的验收后，再评估是否发布 `1.0.0`；阶段 2 的更多模板、筛选参数、
  1D/2D 路径辅助按需求另行排期。

## 任务依赖

```text
T01-CLI_BASELINE ─> T04-INSPECT ─> EXTRACT_* ─> T08-PLOTTING
T02-VOCABULARY ──> T04-INSPECT, CONFIG_*, KPOINTS_*
T03-STRUCTURES ──> T09-CONFIG_INIT, KPOINTS_*
T13-KPOINTS_GENERATE ─> T14-KPOINTS_AUTO
T15-CI_MATRIX / 兼容性 / 发布 ─> 1.0.0 候选
T02-VOCABULARY, T03-STRUCTURES, T09-CONFIG_INIT, T10-CONFIG_DERIVE, T20-INTERACTIVE_MENU ─> T21-LATTICE_EDIT
T02-VOCABULARY, T10-CONFIG_DERIVE, T20-INTERACTIVE_MENU ─> T22-OPTICS_INPUT
T02-VOCABULARY, T10-CONFIG_DERIVE, T20-INTERACTIVE_MENU ─> T23-PAO_PROJECTION ─> T24-PAO_PROPERTIES
```

### M5：后续输入扩展（T21–T25、T28，均已完成）

目标：在已有输入生成和菜单能力之上，增加晶格/结构编辑、optics 直接输入和 PAO 输入；
这些能力不表示当前已发布版本已经支持。

| 任务 | 交付 | 关键验收 |
| --- | --- | --- |
| `T21-LATTICE_EDIT`（已完成） | `ares.cell` 写回；超胞、固定原子方向组合、真空层、二维材料 z 居中；vc-relax 晶格约束 | 写回可重读；方向组合正确；真空/居中单位与语义明确；vc-relax 可设置 `cell_dofree` |
| `T22-OPTICS_INPUT`（已完成） | `nscf --task optics` 直接参数与菜单；保留 fragment | 不写 fragment 可生成 `[OPT]`；单位/范围正确；非 optics 拒绝；提取/绘图仍跳过 |
| `T23-PAO_PROJECTION`（已完成） | SCF/NSCF 后的 PAO 投影、ACBN0/EACBN0 迭代求 U/V 输入 | 主程序 PAO 输入与源约束正确；投影/U-V 路径分开；不混入独立 `ares-pao` |
| `T24-PAO_PROPERTIES`（已完成） | PAO 投影、U/V 求解、性质计算三阶段输入与独立 `ares-pao` 性质输入 | 三阶段入口使用直接选项；`properties` 读取 projection 输入，只生成 ares-pao 性质输入 |
| `T25-NSCF_INPUT`（已完成） | `nscf --task nscf/bands/dos/pdos/optics` 与菜单第二项；删除 `config derive` | 五种固定势任务可生成；菜单第 1/2 项改名；PAO 附加和 optics 保持 |
| `T28-NSCF_KPOINT_RULES`（已完成） | 修正 `nscf`/`bands` k 点模式规则和任务一致性检查 | `nscf` 接受全部模式；`bands` 继续要求 line/explicit；`dos`/`pdos`/`optics` 只对 line 给 warning |

### M6：Python 输入 API（T26，已完成）

目标：让 Python 脚本能从现有模板继续修改 ARES 输入。新增 `AresInput`，支持按 ARES 名称
读写参数、自动创建缺失块、追加表数组条目，并按 ARES 大写名称、数字枚举和布尔写法输出。

| 任务 | 交付 | 关键验收 |
| --- | --- | --- |
| `T26-PYTHON_INPUT_API`（已完成） | 可写 `AresInput`、模板构造入口、`build_pao_config`、文档级本地检查、Python API 指南和 README 开发者文档入口 | 任意词表内参数可修改；缺失块自动补齐；写出前可检查；不改变现有 builder/CLI 行为 |

### M7：ARES2026 PAO 阶段规则同步（T27，已完成）

目标：把 PAO 三阶段的字段归属和允许组合对齐 ARES2026 当前实现。`pao_sparse` 在
files 阶段可用；`pao_hrs_full_fft` 和模型变换计入 standalone post-processing；
projection/U-V 拒绝这些设置。T41 进一步按 ARES2026 删除 `pao_mode`/`pao_output`，
阶段改由入口选择。

| 任务 | 交付 | 关键验收 |
| --- | --- | --- |
| `T27-PAO_STAGE_SYNC`（已完成） | 阶段分类、`files` 触发条件、projection/U-V 拒绝规则和测试 | `pao_sparse`、`pao_hrs_full_fft`、非默认模型变换可触发 `files`；默认模型变换不触发；现有测试保持 |

### M8：输入驱动的菜单与结果选择（T42，已完成）

目标：菜单读取 ARES/ARES-EPC 输入后解析计算状态，在输入生成和后处理两条路径上使用同一
状态。结果菜单按输入打开的功能列出可用 kind，支持数字多选和一次处理多个结果；生成菜单
回填可编辑的源设置。最小 `ares-pao` 输入生成留给后续任务。

| 任务 | 交付 | 关键验收 |
| --- | --- | --- |
| `T42-INPUT_DRIVEN_MENUS`（已完成） | 输入状态解析、结果可用性、数字多选、多 kind CLI、生成表单回填 | 只列可用 kind；`1,2`/`1-3` 可选；单 kind 回归；源设置不丢失 |

### M9：最小 `ares-pao` 性质输入（T43，已完成）

目标：`pao properties` 只生成 `[control]`（prefix/outdir）、`[pao]`，需要能带时再加
line `[kpoints]`；其余上下文由 `ares-pao` 从 `<outdir>/<prefix>.input.toml` 快照继承。

| 任务 | 交付 | 关键验收 |
| --- | --- | --- |
| `T43-PAO_MINIMAL_INPUT`（已完成） | 最小输出、outdir 重定位、k 点判定、快照覆盖保护和检查规则 | 最小形态；outdir 正确重定位；line k 点来源明确；快照不被覆盖 |

## 发布节奏

1. 每个里程碑先完成三件套任务记录和验收测试，再更新 `__version__`。
2. 先构建并上传 `testpypi`，用下面的命令验证；确认无误后发布正式 PyPI。

   ```bash
   python -m pip install \
     --index-url https://test.pypi.org/simple/ \
     --extra-index-url https://pypi.org/simple ares-tools
   ```

3. 上传前运行 `python -m pytest`、`ruff check .`、`ruff format --check .`、
   `python -m build`、`twine check dist/*`。
4. 已发布版本不覆盖；每个版本只做一次正式发布。

## 当前风险与决策门

| 项 | 影响 | 处理 |
| --- | --- | --- |
| ARES 词表与规范一致性 | 名称/枚举表是否与 ARES 输入规范一致 | 按 ARES 输入规范独立维护并测试；不复制 ARES 源码 |
| 真实 ARES 输出夹具 | `T04-INSPECT`/`EXTRACT_*` 的 schema 验收 | 先建立小型真实算例夹具并记录输入、单位和校验和 |
| OQ-07 Python/CI | 语法兼容和发布验证范围 | 已确定 Python >=3.10 和 3.10–3.15 CI 矩阵 |
| GitHub 推送/Trusted Publishing | CI 和发布自动化 | 先确认 GitHub 推送可用；本地 twine 发布不依赖 GitHub |
| `0.1.0` 为骨架版本 | 用户可能误用 | README/发布说明保持“框架阶段”说明，首个功能版本后再提升可用性 |

## 第一版非目标（本路线图不排期）

运行 ARES/DFT、作业提交、WFC/aresbin/PAW 增广、EBS、跃迁偶极、CIF/更多结构格式、
1D/2D 自动路径、磁空间群路径、完整 ARES 科学校验。

PAO 输入生成已拆分为 `T23-PAO_PROJECTION`（投影/ACBN0）和 `T24-PAO_PROPERTIES`
（三阶段入口和独立 `ares-pao` 性质输入）；ARES 原生 optics 输入属于 T22，光学提取/绘图
由 `T37-EXTENDED_POSTPROCESS` R1 支持。
