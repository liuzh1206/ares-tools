# 设计阶段待确认项

- 来源：[项目设计](../architecture/ARES_TOOLS_DESIGN.md)（原第 12 节及第 1 节）
- 状态：已关闭（OQ-01～OQ-09 均已决定）
- 说明：已决项的结论写入设计和[软件架构](../architecture/SOFTWARE_ARCHITECTURE.md)；剩余
  未决项在对应实现阶段前必须冻结。

| ID | 问题 | 状态 | 最晚决策阶段 | 涉及模块 |
| --- | --- | --- | --- | --- |
| OQ-01 | ARES 报告/产物字段的确切文件名、schema 与 `inspect` 依赖字段 | decided | — | `artifacts`、`schemas`、`bands`、`dos`、`optics` |
| OQ-02 | `config apply` 第一版是否只支持顶层 section | decided | — | `config` |
| OQ-03 | 派生配置中 `save_eigen`/`save_bands`/`save_dos` 的默认值 | decided | — | `config` |
| OQ-04 | 是否需要显式 `--with-ares` 配置校验入口 | decided | — | `cli`、`config` |
| OQ-05 | k 点自动路径与 reduced 模式的范围 | decided | — | `kpoints` |
| OQ-06 | 包名、导入名和命令的 PyPI/内部占用与发布流程 | decided | — | 打包与发布 |
| OQ-07 | 支持的 Python 版本与 CI 环境矩阵 | decided | — | 打包、CI |
| OQ-08 | 数据后处理如何定位所需产物 | decided | — | `artifacts`、`cli`、`bands`、`dos` |
| OQ-09 | 生成输入是否必须显式写基础 `[SYS]`/`[SYMMET]` 和任务设置 | decided | — | `config`、`cli`、PAO/EPC 输入生成 |

## OQ-01 ARES 报告与产物 schema（decided，2026-12-24）

- 问题：设计初稿使用 `ares.json` 作为报告名，未冻结真实字段名、版本号、产物清单字段和
  缺少必需字段时的行为。
- 决定：
  - 主报告是 `<outdir>/<prefix>.json`，`schema` 当前为 1；`status` 为
    `running`/`completed`/`failed`/`stopped`，收敛性读 `summary.converged`，产物清单是
    `artifacts`，任务类型是 `calculation`，另有 `input`、`system`、
    `initial_sampling`/`final_sampling` 等公开字段。
  - 运行输入配置默认是 `<dir>/ares.toml`，可用 `--config FILE` 指定；`prefix` 默认 `ares`，
    `outdir` 默认 `./` 且相对输入 TOML 所在目录。报告路径由配置的 `prefix`/`outdir` 解析；
    `--prefix`/`--outdir` 可覆盖。
  - 本工具 `config init` 生成的配置始终显式写入由 cell 派生的 `PREFIX` 和 `OUTDIR = "out"`；
    读取既有 ARES 配置且字段缺失时，仍按 ARES 的 `ares`/`./` 默认解析，避免误读已有运行目录。
  - `inspect` 的 `artifacts` 列表是产物路径依据；数据后处理的自动定位和 `--file` 兜底由
    OQ-08 补充。`inspect` 报告缺失、必需字段缺失或 `schema` 不支持时失败，不解析 `.log`。
  - 支持 `status` 不等于收敛：报告状态和 `summary.converged` 分开输出。
- 依据：ARES 当前运行报告的公开 schema（`<prefix>.json` 及 `status`/`summary.converged`/
  `artifacts` 等字段）和输入规范（`outdir`/`prefix` 默认值、单位、输出设置）。
- 仍需在实现阶段完成：从真实小型 ARES 输出提取 fixture，记录夹具来源、输入、单位、
  提取命令和校验和，写入 `T04-INSPECT` 测试记录并按实际字段修正测试期望。这不阻塞对整体设计的
  确认，但也是 `T04-INSPECT` R0 的验收内容。
- 影响：`inspect`、报告读取和所有数据产物解析的字段/退出码约定。

## OQ-02 config apply 的嵌套范围（decided，2026-12-24）

- 问题：第一版只允许追加/替换不存在的顶层 section，还是允许 `[output.electrostatic]` 等
  嵌套表。
- 决定：第一版只处理简单顶层 section。碎片中的嵌套表、数组 table 和 inline table 无法
  安全合并时明确报错并保留原文件，提示手工合并；不引入 `tomlkit`。section 身份按名称转换
  后的结果判断（大写写法和规范小写写法视为同一节，如 `[KPTS]` 与 `[kpoints]` 同名）。
- 依据：架构 A-09、6.3 节；`toml` 只用于解析和验证，不作为保留注释的序列化器。
- 影响：`config apply` 的解析、文本边界、备份和测试范围。

## OQ-03 派生配置的输出开关默认值（decided，2026-12-24；2026-12-30 更新）

- 问题：`save_eigen`、`save_bands`、`save_dos` 在 `nscf`/`bands`/`dos`/`pdos`/`optics`
  派生配置中的默认值未定义。
- 决定：
  - 派生配置不继承源配置的 `[OUT]`；目标显式写本任务的输出基础（`nscf` 写
    `SAVEEIG = true`，`bands` 写 `SAVEBANDS = true`/`SAVEEIG = true`，`dos`/`pdos` 写
    `SAVEDOS = true`/`SAVEEIG = true`，`optics` 写 `SAVEOPTICS = true`）。`save_proj`
    仍留给 ARES 的能力检查自动处理，避免显式 true 破坏原本可自动关闭的投影请求。
  - 不写 `SAVEEIG = true` 到 `optics` 派生配置；源中的冲突输出开关不会被继承。
  - 不自动增大 `nbnd`；未显式给出时沿用源值或 ARES 默认，并打印“空带请检查”警告。
- 依据：ARES 当前任务输出策略的默认行为；架构 A-05、6.2 节；用户 2026-12-30 要求输入
  带上对应计算类型的基础设置。
- 影响：`config derive` 的变换规则、派生配置的产物期望和测试。

## OQ-04 显式 ARES 校验入口（decided，2026-12-24）

- 问题：是否提供 `--with-ares`，显式调用 ARES 检查生成的配置；该入口不得默认执行。
- 决定：第一版不提供该入口。完整配置校验由用户显式运行 ARES；本工具只做 TOML/名称/类型/
  生成器一致性检查，不把 ARES 变成测试或默认运行的依赖。
- 依据：设计 5.6 节和架构 A-08、10 节。
- 影响：CLI 表面、可选可执行文件发现、错误转义和测试方式；若未来加入，必须作为显式开关
  并记录调用结果和输出。

## OQ-05 k 点自动路径与 reduced 模式范围（decided，2026-12-24）

- 问题：是否提供 1D/2D/3D 自动高对称路径，以及 reduced k 点如何生成。
- 决定：
  - 保留手动 `--path`；自动 `--auto-path` 改用 ASE，通过显式 `--pbc X Y Z` 支持非磁
    1D/2D/3D 晶体；默认 `1 1 1`。磁空间群不处理。
  - ASE 默认路径含逗号分隔多段时采用第一段连续路径并打印警告，不拼接断点；其他段由用户
    通过手动 `--path` 提供。
  - `reduced` 指 ARES 的 `mode = reduced`：`KGEN` 是 3×3 生成矩阵，`KSHIFT` 是生成格点
    偏移；ARES 在运行时按对称性约化。工具不预先计算 IBZ、权重或约化后的显式点列。
  - ASE 和 matplotlib 改为基础依赖，不再提供 `kpath`/`plot` extra，也不以退出码 6 表示
    它们缺失。
- 依据：设计 6.3/6.4、9 节和架构 9 节；ASE 的低维 `pbc`/`bandpath` 能力。
- 影响：`kpoints generate`、`config check` 的 reduced 校验、依赖、任务 T13/T14 和测试。

## OQ-06 包名与发布流程（decided，2026-12-24）

- 问题：`ares-tools`、`ares_tools`、`arestools` 是否已在目标 PyPI 或内部索引可用，以及发布
  流程和版本兼容说明。
- 决定：
  - 分发名使用 `ares-tools`、导入名 `ares_tools`、命令 `arestools`，三者已在打包元数据中
    固定；PyPI 和 TestPyPI 的 `ares-tools` 名称已由 `0.1.0` 占用，名称检查通过。
  - 发布采用本地 `python -m build` + `twine check` + `twine upload`；先 TestPyPI 验证，再
    发布正式 PyPI；版本唯一来源是 `src/ares_tools/__init__.py` 的 `__version__`。
  - token 只保存在仓库外的 `~/.pypirc`（权限建议 `600`），不提交到仓库；后续可改用 PyPI
    Trusted Publishing 和 GitHub Actions。
- 影响：打包元数据、安装测试、发布文档和 `--version` 输出；`0.1.0` 是骨架版本，正式功能
  版本按路线图里程碑发布。

## OQ-07 Python 版本与 CI 矩阵（decided，2026-12-24；更新 2026-12-26）

- 问题：最低 Python 版本和 CI 环境矩阵。
- 决定：
  - 最低版本为 Python **3.10**；`pyproject.toml` 改为 `requires-python = ">=3.10"`，
    Ruff 目标版本改为 `py310`。
  - GitHub Actions 在 `ubuntu-latest` 上验证 Python 3.10–3.15；安装开发依赖后运行
    pytest、`ruff check .` 和 `ruff format --check .`。
  - Python 3.9 不支持；源码和测试分别使用 `zip(..., strict=True)` 与
    `importlib.metadata.entry_points(group=...)`，这些都需要 Python 3.10 及以上。
  - Python 3.10 已过生命周期支持窗口；保留 3.10 兼容是按用户要求。最新 ASE 要求
    Python 3.11，pip 会在 3.10 上选择仍支持该版本的依赖。
  - 跨操作系统矩阵留作后续扩展。
- 依据：ASE/Matplotlib/NumPy 的当前版本要求、项目纯 Python 实现和现有测试验证结果。
- 影响：打包元数据、开发环境、CI、Ruff 目标和发布兼容范围；不新增运行时依赖。

## OQ-08 数据后处理产物定位（decided，2026-12-25）

- 问题：数据后处理如何在不要求用户手工指定文件的情况下，确定能带/投影能带/DOS/PDOS
  等产物路径；目录中存在多个 prefix 时如何处理。
- 决定：
  - 输入配置（`--config` 或默认 `<dir>/ares.toml`）给出 outdir/prefix 时，优先按该
    outdir/prefix 定位。报告存在时优先使用报告声明的同类产物；报告缺失或未声明该产物时，
    按规范文件名查找唯一匹配。
  - 只给 outdir 而没有可用 prefix 时，在 outdir 中按所需产物后缀搜索。如果匹配到多个
    不同 prefix，列出候选并报错，不自动选择；只有一个 prefix 时使用。
  - `--file` 是最后的显式兜底；只有自动定位失败或用户明确覆盖时才使用，仍按 kind、
    schema 和格式校验。
  - 不使用 `.log` 推断科学结果；不把能带/投影能带产物替代 DOS/PDOS。
- 依据：用户要求数据后处理优先使用输入文件的 outdir/prefix，支持手动 outdir 搜索并在
  多 prefix 歧义时报错，指定文件只作为最后手段。
- 影响：`inspect` 保持报告中心；`bands`/`dos`/`pband` 的 extract/plot 及后续范围共享同一
  定位规则，相关错误信息需列出候选 prefix。

## OQ-09 生成输入的基础设置（decided，2026-12-30）

- 问题：`config init`、`nscf`/PAO 派生输入和菜单生成输入，是否必须始终显式写出 ARES 的
  基础设置，而不是依赖 ARES 默认值。
- 决定：
  - 所有生成 ARES/PAO 投影输入的入口写基础 `[SYS]`（`ECUT`/`ERHO`/`NBND`/`OCC`/`SMEAR`/
    `DEGAUSS`）、`[ELEC]` 和 `[SYMMET]`；`SYMM` 缺省为 true，显式 hybrid 为 false。
  - 按计算类型写任务基础：`scf`/`relax`/`vc-relax` 写 `FORCES`/`STRESS = true`；
    `relax`/`vc-relax` 写 `[ION]`，`vc-relax` 写 `[LATT]`；固定势任务写
    `startingpot = file` 和本任务 `[OUT]` 基础，并移除源 `[FORCES]`/`[STRESS]`；`optics`
    写 `[OPT]` 基础；PAO 投影输入写 `[PAO]` 基础。
  - `ares-pao` 的 `pao properties` 保持最小输入，不写 `[SYS]`/`[SYMMET]`；ARES-EPC 输入
    使用自身原生格式和 profile/feature/method 默认值，没有 ARES `[SYS]` 概念。
  - 源显式值和 CLI/API 显式值优先；只补缺失字段，未知字段继续保留。
- 依据：用户 2026-12-30 决定；ARES2026 输入参考的 `[SYS]`/`[OUT]`/任务默认值。
- 影响：`ares/config.py` 的初始化与派生生成、PAO 投影/U/V 输入、所有输入生成测试和
  T09/T10/T23/T25 文档。
