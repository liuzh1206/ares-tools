# T20-INTERACTIVE_MENU 设计

- 任务：`T20-INTERACTIVE_MENU`
- 状态：已完成（R2）
- 范围：`arestools` 的 VASPKIT 风格编号菜单；菜单仅是 CLI 前端
- 非目标：全屏 TUI、第三方 TUI 依赖、持久化用户配置、作业提交、替代命令行参数校验

## 1. 用户决定

- 菜单采用编号选择，`0` 返回/退出，`q` 退出。
- 不进入全屏刷新；在 TTY 下只刷新固定摘要区域（`ESC[nA` 清区域），不清空整个终端。
- `Input file generation` 作为第一项，采用状态化工作流：设置 Task、结构、k 点、Advanced、
  Output 后统一 `Generate input file and exit`；返回上级或切换菜单时保留当前草稿。
- `Structure editing` 也是状态化表单：先选 `Structure file`，当前结构文件持续显示；各结构
  操作不重复询问输入文件。结构选择只保留在菜单会话内。
- 其余多步骤操作也使用状态化表单：Run inspection、Bands/DOS 提取与绘图、Create new input、
  Check configuration、Apply section fragment，以及结构编辑的四个操作表单。每项草稿都保留在
  菜单会话内，摘要持续显示已设置值。
- 表单执行命令失败时留在当前表单，保留设置并显示 CLI 的诊断；用户可修改后重试。成功执行
  后退出菜单。需要覆盖文件时由 Overwrite 开关控制。`Create new input` 的摘要还包括 nscf 的
  PAO 附加状态，以及 pao/optics 的目标任务专属设置。
- 草稿只在当前菜单会话内存在，不写全局配置文件；退出后丢弃。
- Output path 与 Overwrite output 是两个独立菜单项；摘要用 `Overwrite = yes/no` 显示。
- 配置初始化必须显式设置 k 点；菜单支持直接 k 点模式，不要求先执行 `kpoints generate`。
- 选择类输入显示编号，可输入数字或唯一前缀；必填项设置前标注 `(required)`，设置后菜单项
  显示当前模式；摘要中的默认值直接显示实际内容并标注 `(default)`。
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
  1. Input file generation
  2. Structure editing
       Current settings: Structure = ...
       1. Structure file (ares.cell)
       2. Supercell (repeat the cell)
       3. Fix atoms (constrain selected atoms)
       4. Add vacuum layer
       5. Center atoms along z
  3. Run inspection
  4. Bands extraction / plotting
       1. Extract bands/eigenvalues
       2. Plot bands
  5. DOS/PDOS extraction / plotting
       1. Extract total DOS
       2. Extract PDOS
       3. Plot total DOS
       4. Plot PDOS
  6. Create from existing config / check / apply
       1. Create new input
       2. Check configuration
       3. Apply section fragment
  7. PAO input generation
       1. Generate PAO projection input
       2. Generate PAO U/V solve input
       3. Generate PAO properties input
  8. Help
  9. Version
  0. Exit
```

`Input file generation` 的固定摘要菜单：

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
pseudopotential directory、Output prefix。只有实际选择并填写的字段才进入最终 argv；每个提示
说明缩写含义和输入示例（如 PBC 的 3D/2D/1D 例子）。

Create new input 在 target 为 optics 时询问直接光学参数或片段；target 为 pao 或
NSCF 附加 PAO 时询问 PAO 投影/ACBN0/EACBN0 参数。PAO 性质计算（PAO optics 等）与 ARES
原生 optics 是两套输入，分别属于 T24 和 T22。T24 菜单入口改为三个直接设置表单：
projection/U/V 表单直接编辑 PAO 参数，properties 表单按编号多选 ares-pao 性质任务，支持空格分隔和范围输入；
直接编辑 PAO 参数，也不提供主程序性质目标。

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
- 命令预览以 `>>> ` 开头；带选项的命令按多行分行显示（续行缩进并带 `\`）；CLI 错误行以
  `!!! ERROR ` 开头，Hint 行缩进为 `    HINT `；
  成功但 CLI 写 stderr 时以 `*** WARNING ` 开头。下一次执行或确认新命令时，先清除上一次的
  命令预览和诊断块，避免重复堆叠。CLI 的 Hint 会映射到当前表单或上一层菜单的编号，例如
  `choose option 5 (Output path) or option 6 (Overwrite output)`、`edit option 2 (Config file)`；
  无法识别具体选项时，Hint 会列出当前可修改的编号列表。
- 交互终端下用基础 ANSI SGR 给整行上色（命令预览 `>>>` 青色、`!!! ERROR` 红色、
  `*** WARNING` 黄色），不依赖第三方库，不使用 256 色/真彩色；`HINT` 行继承所属
  错误/警告的颜色。
  非 TTY、`NO_COLOR`、`CLICOLOR=0` 或 `TERM=dumb` 时自动关闭颜色。
- 菜单自身的校验错误（缺少必填设置、非法选择、没有设置 k 点等）也以红色 `!!! ERROR` 显示在
  表单头部，并在下一行以红色 `    HINT` 给出应进入的菜单编号/字段（例如
  `HINT choose option 3 (K-points).`）。提示会在用户修改设置、接受有效输入或重新执行前清除；
  如果用户再次提交仍不满足条件，会重新出现。
- 执行成功（返回码 0）后退出菜单。
- 结构操作表单额外显示外层当前结构文件，并为每个操作保留 repeat/atoms/thickness/axes、
  output 和 overwrite 设置。
- 提示中的缩写先说明含义，再给示例；枚举和选项说明按逻辑拆成多行，不要把所有内容挤在一行。
  例如 `Path source` 分三行说明 text/file/auto，`PBC` 单独一行解释含义，再用一行给出 3D/2D/1D
  示例。

这条表单规则是后续菜单功能的默认设计规则，不是只针对现有动作的实现细节。后续新增可配置
菜单操作必须沿用；只有 Help/Version 等确实没有设置项的动作可以保持一次性执行。

## 4. 执行边界

- 菜单只收集参数、打印等价命令行、调用同一个 `main(argv)`。
- 菜单不直接写文件、不复制 ARES 校验、不改变命令退出码。
- 业务命令成功（返回码 0）后退出菜单；失败或取消时留在当前表单。
- Help/Version 执行后仍返回菜单。
- 路径使用 `shlex.join` 显示，执行时使用 argv 列表，不拼 shell 字符串。
- 非 TTY 下无参数运行仍返回用法错误，不进入菜单。
- EOF/Ctrl-C 退出菜单且不输出 traceback。

## 4. 摘要刷新

- 所有编号菜单共用同一个固定区域刷新：一级菜单、子菜单、Advanced 和 Input file generation。
- 区域由菜单或摘要和编号项组成；每次操作后在该区域重绘，不清整个终端。
- 命令执行前清除区域，让命令输出正常打印；之后重新绘制菜单。
- 非 TTY（例如测试捕获）退化为普通重打印，不输出 ANSI 控制符。
- 不引入 curses、rich、textual 或 prompt_toolkit。

## 5. 测试与验收

- 菜单树、帮助/版本入口和返回/退出行为。
- `Input file generation` 的设置保留、摘要更新和最终 argv。
- 无效选择、EOF、非 TTY 行为。
- 菜单动作打印等价命令并调用同一个执行函数。
- 完整 `pytest`、`ruff check`、`ruff format --check`。
