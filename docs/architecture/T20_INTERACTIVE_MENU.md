# T20-INTERACTIVE_MENU 设计

- 任务：`T20-INTERACTIVE_MENU`
- 状态：已完成（R4）
- 范围：`arestools` 的编号菜单；菜单仅是 CLI 前端
- 非目标：全屏 TUI、第三方 TUI 依赖、持久化用户配置、作业提交、替代命令行参数校验

## 1. 用户决定

- 菜单采用编号选择，`0` 返回/退出，`q` 退出。任意输入提示额外支持 `:b` 返回上一级、
  `:q` 退出；返回会取消当前未完成输入并恢复该项编辑前的草稿，其他已设置项保留。
- 菜单启动时在动态刷新区上方打印一次固定提示行 `At any prompt: :b back, :q quit`；
  后续菜单、表单和提示重绘不清除也不重复打印该行。
- 不进入全屏刷新；在 TTY 下只刷新固定摘要区域（`ESC[nA` 清区域），不清空整个终端。
- `SCF/relax input generation` 作为第一项，采用状态化工作流：设置 Task、结构、k 点、
  Advanced、Output 后统一 `Generate input file and exit`；返回上级或切换菜单时保留当前草稿。
- `Structure editing` 也是状态化表单：先选 `Structure file`，当前结构文件持续显示；各结构
  操作不重复询问输入文件。结构选择只保留在菜单会话内。
- 其余多步骤操作也使用状态化表单：NSCF / PAO input generation、Run inspection、Bands/DOS 提取与绘图、
  Check configuration、Apply section fragment，以及结构编辑的四个操作表单。每项草稿都保留在
  菜单会话内，摘要持续显示已设置值。
- Bands/DOS 的提取和绘图表单提供 Config、Prefix、Outdir、File；提取表单还提供 `dat`
  格式、宽表和相对 Fermi 设置，DOS plot 也提供 File。
- 设置 Config/Directory 后自动填入可识别的 Prefix；只有目录且匹配多个 Prefix 且未手动
  指定时，Prefix 字段显示错误色。
- 表单从来源配置自动填入时只更新菜单可修改字段；自动值不显示为用户设置色，用户手动
  修改后才变绿。菜单不显示的源态参数仍由生成命令保留，并按大写写回。
- 来源值不能被目标任务复用或需要用户确认时（如 bands 从 SCF 生成的 k 点设置），字段
  仍由用户设置，并使用 warning 黄色；用户手动设置后变绿。
- 表单执行命令失败时留在当前表单，保留设置并显示 CLI 的诊断；用户可修改后重试。成功执行
  后退出菜单。需要覆盖文件时由 Overwrite 开关控制。`NSCF / PAO input generation` 按 Calculation
  显示 PAO 附加或 optics 设置；PAO 表单项显示 PAO 设置。
- 草稿只在当前菜单会话内存在，不写全局配置文件；退出后丢弃。
- Output path 与 Overwrite output 是两个独立菜单项；摘要用 `Overwrite = yes/no` 显示。
- 配置初始化必须显式设置 k 点；菜单支持直接 k 点模式，不要求先执行 `kpoints generate`。
- 选择类输入显示编号，可输入数字或唯一前缀；泛函/杂化泛函等枚举也使用编号列表。
  必填且未设置的字段以红色显示，设置后变绿色；需要用户确认的值显示 warning 黄色；
  默认字段不染色，用户设置后显示绿色；
  `Current settings` 摘要中的值沿用同一状态颜色。默认值仍标注 `(default)`。
- 输入生成命令（SCF/relax、NSCF、PAO）在执行前确认，确认时显示最终命令、预检 note 和
  warning；只有 warning 会把默认改成 `[y/N]`，note 不改变 `[Y/n]`。warning 不阻止生成，
  选择继续即可；
  取消后回到表单，设置保留。其他设置表单不强制增加确认。
- 片段是补充入口：NSCF 的 k 点、optics 等都能直接生成，不要求用户先准备片段文件。
  NSCF 的 k 点 `K-points` 字段直接设置 mode/参数；`--kpoints FILE` 只作为片段补充。
- PAO properties 的 `Function parameters` 子菜单按功能组设置直接参数；未设置的基础参数在生成
  输入时补 ARES 默认值，显式设置覆盖默认值。
- 每个输入确认都校验格式：三数值字段必须恰好三个数，数值范围、文件路径、生成矩阵和
  路径文本等不合法时拒绝并重试。
- 表单提示与错误共用固定提示区域；下一个提示覆盖上一个提示/错误，重新设置时旧模式参数
  被重置。
- 选择项分行显示，用户输入从新的一行 `> ` 开始。
- 当前上下文块固定在表单菜单和输入提示上方；所有多步骤表单都显示 `Current settings`。
- 菜单文本、提示和错误使用英文；项目文档使用中文。

## 2. 菜单树

```text
arestools menu
  1. SCF/relax input generation
  2. NSCF / PAO input generation
       1. Fixed-potential input (NSCF/bands/DOS/PDOS/optics)
       2. Generate PAO projection input
       3. Generate PAO U/V solve input
       4. Generate PAO properties input
  3. ARES-EPC input generation
  4. Structure editing
       Current settings: Structure = ...
       1. Structure file (ares.cell)
       2. Supercell (repeat the cell)
       3. Fix atoms (constrain selected atoms)
       4. Add vacuum layer
       5. Center atoms along z
  5. Run inspection
  6. Bands extraction / plotting
       1. Extract bands/eigenvalues
       2. Plot bands
  7. DOS/PDOS extraction / plotting
       1. Extract total DOS
       2. Extract PDOS
       3. Plot total DOS
       4. Plot PDOS
  8. PAO results extraction / plotting
       1. PAO result extraction
       2. PAO result plot
  9. Optics extraction / plotting
       1. Optics extraction
       2. Optics plot
  10. ARES-EPC results
       1. EPC result extraction
       2. EPC result plot
  11. Configuration check / apply
       1. Check configuration
       2. Apply section fragment
  12. Help
  13. Version
  0. Exit
```

`SCF/relax input generation` 的固定摘要菜单：

```text
Current settings:
  Task / Structure / Outdir / K-points / Advanced / Output
  Overwrite = no

1. Task (scf/relax/vc-relax/md)
2. Structure / output directory
3. K-points
4. Advanced settings (spin, XC, cutoffs, ...)
5. Output path
6. Overwrite output (no)
7. Generate input file and exit
0. Back
```

`Advanced` 子菜单包含 Spin and SOC、XC and hybrid functional、vdW correction、DFT+U and V
corrections、Cutoff and FFT grid、Cell constraints (vc-relax only)、Species mapping and
pseudopotential directory、Output prefix。XC and hybrid functional 的泛函选择
（`default`、`pbe`、`pbe0`、`hse06`、`b3lyp`、`lda`、`scan`、`r2scan`）和 XC backend
都显示编号，可输入数字或名称。只有实际选择并填写的字段才进入最终 argv；每个提示
说明缩写含义和输入示例（如 PBC 的 3D/2D/1D 例子）。

`NSCF / PAO input generation` 是菜单节点，直接含固定势输入表单和三个 PAO 输入生成动作。
固定势输入表单用 Calculation 选择 nscf/bands/dos/pdos/optics。nscf 任务提供
Attach PAO 和 PAO 设置，optics 任务提供直接参数或片段输入；nscf 接受全部 k 点模式，
bands 需要直接 line 或 explicit k 点（或补充片段），dos/pdos/optics 默认复用源 SCF 网格。
ARES 原生 optics 是独立
fixed-potential 计算，不是 SCF/NSCF 布尔开关；PAO 的 `pao_optics` 属于 T24 性质任务。
T24 的三个 PAO 输入生成动作直接位于该菜单内：projection/U/V 表单直接编辑
PAO 参数，properties 表单按编号多选 ares-pao 性质任务，支持空格分隔和范围输入。

`Structure editing` 表单的固定摘要：

```text
Structure editing
Current settings:
  Structure = ares.cell (default)
```

先选 `Structure file`，之后一直显示在当前结构文件摘要中；Supercell、Fix atoms、Vacuum layer
和 Center along z 都使用该结构，操作表单失败时保留当前结构文件和参数。菜单默认输出分别为
`supercell.cell`、`fix.cell`、`vacuum.cell`、`center.cell`。


## 3. 表单行为

所有表单的共同行为：

- 摘要固定显示在表单菜单和输入提示上方。
- 每个设置项可反复选择并修改，菜单项编号会随当前任务变化（例如 nscf 增加 PAO 附加项，
  pao 增加 PAO 设置，optics 增加光学设置，vc-relax 增加晶格自由度）。
- 执行失败时不退出表单、不丢草稿；CLI 的文件不存在、输入范围或强制覆盖提示会留在终端，
  菜单不再额外追加通用的 `Command exited with code ...` 行。
- 输入生成命令在执行前确认。菜单先用 `--dry-run` 预检，确认页显示最终命令、当前表单的
  `Current settings` 摘要与该命令的 warning（不重复显示已经展示的 warning/note）；
  有 warning 时默认 `[y/N]`，无 warning 时默认
  `[Y/n]`，note 不改变默认。warning 不阻止生成；`y` 继续，直接回车按默认值处理。取消时清除
  命令块并回到
  同一表单，设置保留。SCF/relax 的 `config init` 没有派生 warning，但保留同一确认流程。
- 命令预览以 `>>> ` 开头；带选项的命令按多行分行显示（续行缩进并带 `\`）；CLI 错误行以
  `!!! ERROR ` 开头，Hint 行缩进为 `    HINT `；
  成功但 CLI 写 stderr 时以 `*** WARNING ` 开头。下一次执行或确认新命令时，先清除上一次的
  命令预览和诊断块，避免重复堆叠。CLI 的 Hint 会映射到当前表单或上一层菜单的编号，例如
  `choose option 5 (Output path) or option 6 (Overwrite output)`、`edit option 2 (Config file)`；
  无法识别具体选项时，Hint 会列出当前可修改的编号列表。
- 交互终端下，超长的 `ERROR`、`WARNING`、`HINT` 行按词换行；续行缩进与消息正文起始列一致
  （ERROR 10 列、WARNING 12 列、HINT 9 列），不回到行首。非 TTY 保持整行原文，便于捕获和
  管道处理。
- 交互终端下用基础 ANSI SGR 给整行上色（命令预览 `>>>` 青色、`!!! ERROR` 红色、
  `*** WARNING` 黄色、已设置字段绿色），不依赖第三方库，不使用 256 色/真彩色；`HINT` 行
  继承所属错误/警告的颜色。字段状态规则：必填未设置红色；需要用户确认的值 warning 黄色；
  用户设置后绿色；默认值不染色。`Current settings` 摘要中的值同步使用该规则；
  用户重开表单时，会话内已设置状态仍保留。
  非 TTY、`NO_COLOR`、`CLICOLOR=0` 或 `TERM=dumb` 时自动关闭颜色。
- 菜单自身的校验错误（缺少必填设置、非法选择、没有设置 k 点等）也以红色 `!!! ERROR` 显示在
  表单头部，并在下一行以红色 `    HINT` 给出应进入的菜单编号/字段（例如
  `HINT choose option 3 (K-points).`）。提示会在用户修改设置、接受有效输入或重新执行前清除；
  如果用户再次提交仍不满足条件，会重新出现。
- 执行成功（返回码 0）后退出菜单。
- 结构操作表单额外显示外层当前结构文件，并为每个操作保留 repeat/atoms/thickness/axes、
  output 和 overwrite 设置。
- 提示中的缩写先说明含义，再给示例；枚举和选项说明按逻辑拆成多行，不要把所有内容挤在一行。
  例如 `Path source` 分三行说明 auto/text/file（编号 1/2/3），`PBC` 单独一行解释含义，再用一行给出 3D/2D/1D
  示例。

这条表单规则是后续菜单功能的默认设计规则，不是只针对现有动作的实现细节。后续新增可配置
菜单操作必须沿用；只有 Help/Version 等确实没有设置项的动作可以保持一次性执行。

## 4. 执行边界

- 菜单只收集参数、打印等价命令行、调用同一个 `main(argv)`。
- 菜单不直接写文件、不复制 ARES 校验、不改变命令退出码。
- 业务命令成功（返回码 0）后退出菜单；失败或取消时留在当前表单。
- 命令确认提示中的 `:b` 等同取消：清除本次命令预览和预检提示并回到表单；`:q` 退出菜单。
- 顶层菜单的 `0`、`:b` 退出；`q`、`:q` 退出。
- Help/Version 执行后仍返回菜单。
- 路径使用 `shlex.join` 显示，执行时使用 argv 列表，不拼 shell 字符串。
- 非 TTY 下无参数运行仍返回用法错误，不进入菜单。
- EOF/Ctrl-C 退出菜单且不输出 traceback。

## 4. 摘要刷新

- 所有编号菜单共用同一个固定区域刷新：一级菜单、子菜单、Advanced 和 SCF/relax input generation。
- 菜单启动时的快捷键提示行位于动态区域之外，只打印一次；摘要刷新和命令/错误清除不会覆盖
  或重打它。
- 清除行数按终端列宽计算实际显示行数；长命令行、长 HINT 和中文/全角字符折行时也按占用行数
  清除，不会在重试后残留重复的命令首行。
- 长诊断的输出折行与清除使用同一套列宽/宽字符计算，续行与正文对齐。
- 区域由菜单或摘要和编号项组成；每次操作后在该区域重绘，不清整个终端。
- 命令执行前清除区域，让命令输出正常打印；之后重新绘制菜单。
- 非 TTY（例如测试捕获）退化为普通重打印，不输出 ANSI 控制符。
- 不引入 curses、rich、textual 或 prompt_toolkit。

## 5. 测试与验收

- 菜单树、帮助/版本入口和返回/退出行为。
- `SCF/relax input generation` 的设置保留、摘要更新和最终 argv。
- 输入生成确认、note/warning 预检、默认 `[y/N]`/`[Y/n]` 和取消行为。
- 长 ERROR/WARNING/HINT 的续行缩进对齐，以及长诊断的清除行数。
- PAO properties 的 Function parameters 菜单和默认参数生成。
- 字段与摘要的必填/已设置/默认状态颜色，以及重开表单后的状态保留。
- 编号枚举（泛函/XC backend 等）和直接 k 点生成。
- 无效选择、EOF、非 TTY 行为。
- 菜单动作打印等价命令并调用同一个执行函数。
- 完整 `pytest`、`ruff check`、`ruff format --check`。
