# 发布与兼容说明

## 版本状态

- 当前包版本：`0.5.2`。
- 版本号不会因为后续硬化任务自动提升；是否发布 `1.0.0` 由 T19 和用户决定。
- 版本号唯一来源是 `src/ares_tools/__init__.py` 的 `__version__`；`--version` 同时报告包版本
  和 ARES 报告 schema。

## 0.5.2 主要变化

- 绘图统一升级为科研风格（统一调色板、STIX 数学字体、`Γ` 高对称点格式化、发散色图、
  色条和软填充样式），并将 `plotting/pao.py` 拆分为 `plotting/pao/` 子包；各绘图命令共享
  `--figsize`/`--dpi`/`--title` 样式选项。
- 恢复 `bands plot` 与 `epc plot`（声子色散）纵轴四边向内的主/次刻度；自旋能带图补充
  spin 图例。
- `dos plot` 默认 `--energy-unit` 改为 `ev`，存在 Fermi 能时将横轴统一平移为
  `E - E_F (eV)` 并在 `0.0` 处绘制 Fermi 参考线；`--energy-window` 按显示坐标解释且不
  截断底层数据，新增软填充以及超过 6 通道时的外部图例。
- `optics plot` 新增 `--yscale linear|log|symlog`、`--linthresh` 和 `--diagonal-only`；
  `pao plot` 新增 `--diagonal-only`、`--energy-window` 及 `--fermi-energy-ha` 覆盖，
  `derived` 结果改为 3×2 网格。
- 交互结果菜单分离 `Run dir`（`--dir`）和 `Outdir`（`--outdir`）：选择 `Config` 后只在
  `Outdir` 中性显示 `CTRL.OUTDIR`，不再覆写 `Run dir` 或额外传入 `--outdir`；手动编辑
  `Outdir override` 才变绿并传递 `--outdir`。表单未改动字段不再误标为已触碰绿色。
- 输入与结果处理加固：`nscf --attach-pao` 补齐 `PAO_PROJECTION_DEFAULTS`；
  `dos extract --wide` 对 `PdosData` 保留 `dos_up`/`dos_down` 列；
  `validate_pao_properties` 校验未知属性；`resolve_result_root` 支持 PAO 快照合并与
  `--file` 自推导；EPC 方法默认值大小写不敏感，EPC YAML 拒绝 `NaN`/`Inf` 与缺失键；
  `optics` 严格校验 `# ARES optics` 文件头；PAO 列单位自动填充。
- CLI 与菜单细节修复：`--file` 与单个 `--kind` 不匹配时报错；多 kind 输出目录允许含
  点号的目录名（仅拒绝已知产物后缀）；修复配置枚举注释（`SYS.VDWCORR`、
  `ADV.DFTU.UTPROJ`）与输入输出覆盖保护。

### 兼容性提示

- `dos plot` 默认 `--energy-unit` 由 `ha` 改为 `ev`，并在存在 Fermi 能时横轴按
  `E - E_F (eV)` 平移；`--energy-window` 按显示坐标解释。
- `bands plot` 和声子色散图纵轴恢复向内主/次刻度线。
- `nscf --attach-pao` 生成的投影输入现在补齐 `PAO_PROJECTION_DEFAULTS` 基础默认值。
- `dos extract --wide` 导出 PDOS 时保留 `dos_up`/`dos_down` 列，不再丢失自旋通道。
- 最低 Python（>=3.10）和运行时依赖要求不变。

## 0.5.1 主要变化

- ARES-EPC 输入键表和生成默认值同步到 ARES-EPC v1.0.0（`10eba0bd`）：当前注册键为
  88 个，改用 `phononTemperatureRangeK`、`phononDosRangeTHz`、`elphBandRange`、
  `elphTemperatureRangeK` 及 `*GiB`/`*MiB` 内存键；新增 `saveElphMatrix`，删除
  `epcSiteSymmetryProjectionMode`、`minSupercellLength`。
- `EpcInput.load`、`EpcInput.set` 和 `--set` 都按当前键表校验，旧版改名/删除键报错，
  不自动迁移。
- EPC 生成默认值跟随当前文档：展宽三元组 `[0.05, 0.5, 0.05]`、DOS/alpha2F 范围
  `auto`、elph 默认 `saveElphMatrix = true`；Eliashberg 不再写入
  `scEliashbergSourceBroadeningEV = 0.05`。
- 超导结果读取 ARES-EPC v1.0.0 的 `artifact: sc_tc`，按顶层 `method` 识别
  MAD/McMillan 并保留 `omega_2_*` 等条目字段；固定文件名不变。

### 兼容性提示

- 旧版 EPC 输入键（如 `tempRange`、`dosRange`、`elphNumBands`、`elphTemperature`、
  `*MB` 内存键）不再接受；请改用 v1.0.0 键名。
- 旧版 `artifact: sc_mad_tc`/`sc_mcmillan_tc` 的结果文件不再兼容，请使用 ARES-EPC
  v1.0.0 写出的 `artifact: sc_tc` 结果。
- 最低 Python 和运行时依赖要求不变。

## 0.5.0 主要变化

- 菜单读取输入配置后解析计算状态，只列出输入启用的受支持结果，并支持数字/范围/名称
  多选；生成菜单从源输入回填 PAO、光学、NBND 等可编辑设置。
- 菜单按实际终端宽度显示，避免状态栏或报错区重复；PAO plot 只显示所选 kind 的相关
  选择器。菜单顶部固定显示 `Shortcuts: :b back, :q quit`，任意输入提示可用 `:b`
  返回上一级、`:q` 退出菜单。
- 交互菜单的 `line` k 点先选 Path source（`1=auto`、`2=text`、`3=file`），再填路径/PBC，
  最后问每段点数；Shift 按 k 点模式校验。生成命令确认页保留 `Current settings` 摘要。
- 生成输入补齐基础设置：`[SYS]`/`[ELEC]`/`[SYMMET]` 默认、任务 `[OUT]`、`[ION]`/`[LATT]`、
  `[OPT]`；SCF/relax/vc-relax 写 `FORCES`/`STRESS`，固定势输入移除源力/应力开关。
  `pao properties` 仍是最小 `ares-pao` 输入，不写 `[SYS]`。
- ARES/PAO 结果表单选定输入配置后，若目录尚未手动修改，会自动跟到输入配置的 outdir；
  手动设置的目录保持不变。
- 所有绘图统一科研风格（衬线字体、无网格/图例边框、300 dpi；除能带图和声子色散图的
  纵轴外，坐标轴使用四边向内的主/次刻度）；
  `optics plot` 和 PAO `eps`/`sigma` 默认每个张量分量、每个实/虚部各占一个独立面板和
  独立纵轴（`--component all --part both` 共 12 个分组面板）。能带图和声子色散图的
  纵轴只保留数值标签、不画刻度线；能带图单自旋用黑色线条，自旋极化时 spin 1 黑色、
  spin 2 红色并画在同一张图，声子色散所有模式使用同一种颜色。
- PAO `eps`/`sigma` 光学图新增 `--yscale linear|log|symlog`（默认 `linear`）和
  `--linthresh`（`symlog` 默认 `0.1`）；`log` 只在所选面板数据全正时允许；菜单显示
  `Y scale` 和 `Symlog linthresh`；纵轴主刻度为 `10^x` 形式并带小刻度。
- `pao properties` 只生成最小 `ares-pao` 输入：`[control]` 默认含
  `calculation = "pao"`/`prefix`/`outdir`，加 `[pao]`，仅在 `pao_bands` 时写 line
  `[kpoints]`；可用 `--kpoints` 提供 line k 点或片段。来源 outdir 重定位，输出拒绝覆盖
  来源输入、k 点片段及其 `<outdir>/<prefix>.input.toml` 快照。
  `config check`/`AresInput.validate()` 接受无 `[[SPEC]]` 的最小 PAO 输入。
- `--kind` 可重复；多结果时 `-o` 为输出目录，单结果保留原有 stdout/默认文件名。
  PAO/EPC 结果未给 `--kind` 时可由输入配置推导；EPC 结果新增 `--config`。
- 对齐 ARES2026 当前 PAO 输入契约：删除 `pao_mode`/`pao_output`，PAO 阶段由运行入口
  决定；`pao properties` 接受可组装模型的输入且不写模式键，`pao_bands` 要求 line k 路径。
- 支持 `[parallel]` 新增的 `fft_y_ranks`/`fft_groups`/`fft_split_2d`，以及
  `control.read_restart`/`read_rho`/`read_wfc` 和 PAO 路径的输入目录解析。
- 读取 ARES2026 的新 `.dat` 空白列格式（含无 tab 的 `# node` 行和 tab 分隔的 PDOS
  manifest），并识别 `.input.toml`、`.pao.log`、`.pao.json` 产物。
- 旧输入中的 `pao_mode`/`pao_output` 在 ares-tools 的输入生成路径中明确报错。

### 兼容性提示

- 单 kind 的提取/绘图默认输出保持不变；多 kind 必须写文件，`-o` 表示目录。
- 菜单在提供有效输入时只显示输入启用的结果，并使用可用 kind 列表；不提供输入或输入
  缺失时保持原手工选择。
- `pao properties` 不再复制来源的 `structure`、`[[SPEC]]`、`[system]`、`[electrons]` 和
  `[output]` 等块；`calculation = "pao"` 是生成器的默认值。依赖来源上下文字段的下游脚本
  应读取 `ares-pao` 输入所引用的快照或其运行产物；性质后处理仍请用 `ares-pao` 入口运行。
- `optics`/`pao eps`/`pao sigma` 的 `--part both` 现在把每个分量的实部和虚部分别画到
  独立面板（仍是单个图片文件）；`--part real|imag` 只画对应部分。单分量仍只有该分量
  的面板；图片统一使用科研风格。
- PAO `eps`/`sigma` 的默认 y 轴仍是 `linear`；非默认比例需要通过 `--yscale` 或菜单
  `Y scale` 显式选择，旧调用不受影响。

## 0.4.2 主要变化

- Python 最低支持版本降到 3.10；CI 矩阵覆盖 3.10–3.15。
- 明确运行时依赖下限：`numpy>=1.26.4`、`toml>=0.10.2`、`ase>=3.24`、
  `matplotlib>=3.8.4`。
- EPC 生成输入改为行内字段注释；`EpcInput.load` 支持行内 `#`/`!` 注释。
- 生成器按 `calcType` 写入常用 phonon/elph/superconductor 默认配置，并默认打开常用
  phonon 后处理功能和 elph lambda/alpha2F/phonon self-energy；显式值仍优先。
- EPC 的 `structFile` 改为相对输出文件所在目录的路径；ARES-EPC 从运行工作目录解析，运行时需
  从输出目录启动或保持相对路径有效。
- Python 输入 API 的 `render`/`write` 和直接写输入的 API 函数默认带字段注释，并支持
  `comments=False` 关闭。

### 兼容性提示

- Python 3.9 及更早版本不再支持；最低版本为 3.10。
- EPC 生成输入的字段注释改为行内格式；`structFile` 改为相对输出文件所在目录。

## 0.4.1 主要变化

- 新增 `AresRun`/`ResultReader` 位置绑定类，统一绑定 `directory`/`config`/`prefix`/`outdir`
  并转发 `inspect` 和结果读取；不缓存数据、不写文件、不改变定位规则。
- 包顶层补充与 CLI 等价的 import 接口：结果定位/读取/转换/导出、绘图、`config apply`、
  配置写入、k 点生成、`inspect --json` 载荷、`run_menu`，以及 `EpcInput.write(..., dry_run=True)`。
- README 按命令行、交互菜单和 Python 导入三层按模块重组；[Python API](PYTHON_API.md)
  增加位置绑定类、结果读取和自定义绘图说明。

## 0.4.0 主要变化

- 新增原生光学、`ares-pao` 文本结果和 ARES-EPC 文本/YAML 结果后处理：
  `optics extract/plot`、`pao extract/plot`、`epc extract/plot`。PAO 绘图覆盖 23 个
  注册类型并支持输入配置驱动的 `cond_*`/`linresp.*`；EPC 绘图覆盖 14 个类型。
- 新增 `epc input`：从 ARES TOML 生成 `phonon`/`elph`/`superconductor` 控制输入，
  覆盖 89 个注册键、专用选项、状态化菜单和覆盖保护；`superconductor` 不需要结构源。
- 新增 `EpcInput` Python API，支持 `load`、`from_ares`、`from_superconductor`、`set`
  和 `write`；`load` 接受 ARES-EPC 原生写法（无引号标量、无方括号数组、
  `#`/`!` 行内或整行注释、`/` 整行注释和续行）。
- `optics`、`pao`、`epc` 提取支持 `--format dat`（空格分隔宽表）；`bands`/`dos` 已有的
  Origin 宽表行为保持不变。
- 生成的 ARES/PAO/EPC 输入带字段注释：ARES TOML 使用行内注释，ARES-EPC 生成器使用整行
  注释；枚举字段说明数值码含义。
- PAO 投影/U/V 输入补常用 ARES 默认参数，性质输入按所选任务补默认参数；EPC 功能/方法
  开关补缺失基础参数。显式来源、CLI 和菜单值优先。
- 交互菜单把输入生成和结果后处理分组：ARES-EPC 输入入口为第 3 项，ARES-EPC 结果入口为
  第 10 项，Configuration 为第 11 项。

### 兼容性提示

- 顶层菜单编号发生变化；脚本/文档如果记录旧编号，请按当前菜单更新。
- ARES-EPC 生成输入带行内字段注释，解析器也接受 `#`/`!` 整行注释。EPC 的 `structFile`
  现在相对输出文件所在目录；运行 ARES-EPC 时需保持该相对路径有效。
- 现有 `inspect`、`config`、`nscf`、PAO 输入生成和结果提取命令的参数语义保持不变。

## 0.3.2 主要变化

- `bands extract` 和 `dos extract` 增加宽表输出（`--wide`）和 `--relative-to-fermi`；
  宽表可导出 CSV/TSV/JSON，也可导出带注释、空格分隔的 `.dat`。
- `.dat` 省略 `-o` 时按 `<prefix>.arestools.<kind>.dat` 写文件；双自旋拆成 `.up.dat` 和
  `.down.dat`。CSV/TSV/JSON 默认仍写 stdout，现有长表和 CLI 行为不变。
- 数据后处理和绘图统一按输入配置的 outdir/prefix 定位；报告缺失或未声明该产物时按规范
  文件名查找。只给 outdir 且没有配置/命令行 prefix 时搜索，多个不同 prefix 会报错并要求
  用 `--prefix` 指定；`--file` 是最后的显式兜底。`bands plot` 和 `dos plot` 也支持
  `--file`。
- Bands/DOS 的提取和绘图菜单提供 Config、Prefix、Outdir、File；设置 Config 或 Directory
  后自动填入可识别的 prefix，多 prefix 且未指定时显示为红色。
- NSCF 菜单从 Source SCF 读取菜单可改的 K-points 和 NBND；自动值保持默认色，手动修改后
  才变绿。`bands` 的 K-points 在用户确认前显示 warning 黄色；结构、赝势、XC、nspin、
  cutoff、FFT grid 等参数不显示，但生成输入时保留并写成大写。

### 兼容性提示

- 现有 `inspect` 仍以报告为中心；数据后处理的报告优先顺序和显式 `--file` 仍保留。
- 需要 stdout 的 `.dat` 输出请显式传 `-o -`；省略 `-o` 时会写默认文件。

## 0.3.1 主要变化

- 新增可写的 `AresInput` Python API，支持从 init/derived/PAO 性质模板或现有文件构造输入；
  支持按路径修改参数、追加列表/表数组条目、自动建块，并在写出前做本地检查。
- 对齐 ARES2026 当前 PAO 阶段规则：`pao_sparse`、`pao_hrs_full_fft`、模型变换和
  standalone post-processing 判定；补齐相关任务文档。
- `nscf` 接受全部 k 点模式；`bands` 保留 line/explicit 限制；其他固定势任务的 line
  模式只给 warning。
- 生成 TOML 时，双层数组逐项换行；`config init` 和 `nscf` 派生输出使用字段注释，光学
  输入补全 `OMEGAMAX`/`NEDOS`/`CSHIFT` 及基础字段注释。
- `config init` 默认输出改为 `<task>.toml`（SCF 为 `scf.toml`），菜单默认同步；显式 `-o`
  行为不变。
- 自动高对称路径的断开段/PBC 说明改为 note，不再触发 warning HINT 或把确认默认改为
  `[y/N]`。
- 补齐 Python classifiers；PyPI 元数据中的 Python 版本徽章会在本版本修复。

### 兼容性提示

- `config init` 省略 `-o` 时的默认文件从 `ares.toml` 改为 `<task>.toml`；依赖旧默认名的
  脚本请显式传 `-o ares.toml`。
- `config check` 和 `inspect` 的默认配置文件仍为 `ares.toml`；使用其他文件名时显式传入。
- 现有 CLI 子命令、参数语义、退出码、报告/数据 schema、列名和单位保持不变。

## 0.3.0 主要变化

- 新增独立的 `nscf` 输入生成入口，覆盖 `nscf`/`bands`/`dos`/`pdos`/`optics`；
  `config derive` 的命令行和菜单入口移除，旧命令改用 `arestools nscf --from ...`。
- k 点和 optics 都支持直接生成；`--kpoints FILE`、`--optics-file` 仍作为补充片段入口。
- 新增 PAO 三阶段 `pao projection`、`pao uv`、`pao properties` 和独立 `ares-pao`
  性质输入；`pao properties` 菜单支持按功能设置参数，并在未显式设置时写入 ARES 默认值。
- 交互菜单增加生成前确认、warning 预检、字段状态颜色、长诊断换行对齐，以及直接 k 点设置。
- `config init`、`config check`、`config apply`、结构编辑、结果提取和绘图入口保留；
  PAO 这部分只生成输入，计算由外部程序完成。

## 运行环境

- Python：最低 3.10；CI 验证 3.10–3.15（Ubuntu）。Python 3.10 下 pip 会选择仍支持
  3.10 的依赖版本。
- 运行时依赖：`numpy>=1.26.4`、`toml>=0.10.2`、`ase>=3.24`、`matplotlib>=3.8.4`；
  ASE 会带入 SciPy。
- 开发依赖：`pytest`、`ruff`、`build`、`twine`。
- 运行时没有可选依赖分组，也没有全局用户配置文件。

## ARES 格式兼容

| 输入/输出 | 当前兼容范围 | 不兼容时行为 |
| --- | --- | --- |
| ARES TOML 输入 | 大写官方名称、规范小写名称；枚举词或数字；布尔 `true`/`false` 或 `1`/`0` | 未知名称/类型/枚举报错；未知字段保留并警告 |
| 运行报告 `<prefix>.json` | schema 1；必需字段/产物清单/状态/收敛字段 | 缺少必需字段或不支持 schema 明确失败 |
| `.eigen.dat` | schema 1；支持 `unavailable` 明确标记 | 缺列/坏行/不支持 schema 失败 |
| `.bands.dat` | schema 1（标量）和 schema 2（共线自旋） | 缺列/坏行/不支持 schema 失败 |
| `.dos.dat`/`.pdos.dat` | schema 1；标量/自旋、通道标签和 `unavailable` | 缺列/坏行/不支持 schema 失败 |
| `.optics.dat` | schema 1，13 列，提供解析和 CSV/TSV/JSON/`.dat` 导出；缺少当前 `momentum_unit`/`normalization` 头时明确失败 | 缺头/坏行/不支持 schema 失败 |
| `ares-pao` 文本结果 | 提供 `pao extract`；23 个注册结果类型提供 `pao plot`，`cond`/`linresp` 从输入配置驱动；模型/基组表不在结果范围内 | 不支持或损坏的表明确失败 |
| ARES-EPC 文本/YAML | 提供 `epc extract`；14 个注册结果类型提供 `epc plot`；超导结果使用 `artifact: sc_tc` 加 `method` 区分 MAD/McMillan；HDF5 和内部工作流 YAML/DAT 不在范围内 | 不支持或损坏的结果明确失败 |
| ARES-EPC 控制输入 | `epc input` 从 ARES TOML 生成 `dftCode=ares` 的 `phonon`/`elph`/`superconductor` 输入；支持 v1.0.0 的 88 个注册键 `--set` | 未知键（含旧键）/非法流程约束明确失败 |

单位按文件里的声明保留；需要 eV/Ha 双列时只作为显式导出列，不做自动换算。`inspect` 以
报告和 `artifacts` 为准；数据后处理按总体设计 7.1.1 的输入配置 outdir/prefix、outdir
搜索和显式文件顺序定位。

## 变更与弃用

- 公开 CLI 选项、退出码、JSON/CSV/TSV/`.dat` schema、列名和单位属于兼容契约。
- Python 包顶层稳定导出包括 `main`、`run_menu`、`AresRun`、`ResultReader`、`AresInput`、
  `EpcInput`、结构读写/编辑、配置构建/检查/写入（`build_init_config`、
  `build_derived_config`、`build_pao_config`、
  `write_init_config`、`derive_config`、`generate_pao_config`、`check_config`、
  `apply_fragment`）、k 点生成与解析（`build_fragment`、`render_fragment`、`ase_auto_path`
  等）、结果定位/读取/转换（`resolve_data_source`、`read_*`、`*_to_dataset`）、导出
  （`render_dataset`、`Dataset`、`ColumnSpec`）、绘图（`plot_*`）、`inspect_run`、
  `inspect_payload` 和 `__version__`；内部模块不承诺稳定。
- 遇到不支持的格式或 schema 会直接报错，不会悄悄退回 legacy 模式。以后如果加 legacy 模式，
  需要显式开启，并附迁移说明。
- 破坏性接口变化先在设计和开放问题中记录，再提供迁移说明和版本说明。
- 配置文本合并保留未触及内容；新功能不改变既有 k 点/配置字段语义。
- 还没做的功能会在 README 和使用指南里标明。PAO 输入生成由 T23/T24 支持；实际计算和
  结果解析由外部程序负责。

## 发布检查

T18/T19 执行并在任务记录中保存：

1. 版本号和 `__version__`/元数据一致；
2. 全量 pytest、`ruff check .`、`ruff format --check .`；
3. `python -m build`、`twine check`；
4. 临时干净环境安装 wheel/sdist 并运行 `arestools --version`；
5. 先 TestPyPI，再正式 PyPI；未经用户明确确认不执行上传、tag 或 push。
