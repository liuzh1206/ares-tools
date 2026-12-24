# T20-INTERACTIVE_MENU 设计

- 任务：`T20-INTERACTIVE_MENU`
- 状态：已完成（R2）
- 范围：`arestools` / `arestools --menu` 的 VASPKIT 风格编号菜单；菜单仅是 CLI 前端
- 非目标：全屏 TUI、第三方 TUI 依赖、持久化用户配置、作业提交、替代命令行参数校验

## 1. 用户决定

- 菜单采用编号选择，`0` 返回/退出，`q` 退出。
- 不进入全屏刷新；在 TTY 下只刷新固定摘要区域（`ESC[nA` 清区域），不清空整个终端。
- `Input file generation` 作为第一项，采用状态化工作流：设置 Task、结构、k 点、Advanced、
  Output 后统一 `Generate input file and exit`；返回上级或切换菜单时保留当前草稿。
- `Structure editing` 也是状态化表单：先选 `Structure file`，当前结构文件持续显示；各结构
  操作不重复询问输入文件。结构选择只保留在菜单会话内。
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
- 当前上下文块固定在子菜单和输入提示上方：`Input file generation` 和 `Structure editing`
  显示 `Current settings`，其他功能显示动作上下文块。
- 菜单文本、提示和错误使用英文；项目文档使用中文。

## 2. 菜单树

```text
arestools menu
  1. Input file generation
  2. Structure editing
       Current settings: Structure = ...
       1. Structure file
       2. Supercell
       3. Fix atoms
       4. Vacuum layer
       5. Center along z
  3. Run inspection
  4. Bands extraction / plotting
       1. Extract bands/eigenvalues
       2. Plot bands
  5. DOS/PDOS extraction / plotting
       1. Extract total DOS
       2. Extract PDOS
       3. Plot total DOS
       4. Plot PDOS
  6. Derive / check / apply configuration
       1. Derive target configuration
       2. Check configuration
       3. Apply section fragment
  7. Help
  8. Version
  0. Exit
```

`Input file generation` 的固定摘要菜单：

```text
Current settings:
  Task / Structure / Outdir / K-points / Advanced / Output
  Overwrite = no

1. Task
2. Structure / outdir
3. K-points
4. Advanced
5. Output path
6. Overwrite output (no)
7. Generate input file and exit
0. Back
```

`Advanced` 子菜单包含 Spin/SOC、XC/hybrid、vdW、DFT+U/V、Cutoff/FFT、
Cell constraints (vc-relax)、Species/pseudo directory 和 Prefix。只有实际选择并填写的字段才进入
最终 argv。

Derive configuration 在 target 为 optics 时询问直接光学参数或片段；target 为 pao 或
NSCF 附加 PAO 时询问 PAO 投影/ACBN0/EACBN0 参数。PAO 性质计算（PAO optics 等）与 ARES
原生 optics 是两套输入，分别属于 T24 和 T22。

`Structure editing` 表单的固定摘要：

```text
Structure editing
Current settings:
  Structure = ares.cell (default)
```

先选 `Structure file`，之后一直显示在当前结构文件摘要中；Supercell、Fix atoms、Vacuum layer
和 Center along z 都使用该结构，操作失败返回菜单时保留选择。


## 3. 执行边界

- 菜单只收集参数、打印等价命令行、调用同一个 `main(argv)`。
- 菜单不直接写文件、不复制 ARES 校验、不改变命令退出码。
- 业务命令成功（返回码 0）后退出菜单；失败或取消时留在菜单。
- Help/Version 执行后仍返回菜单。
- 路径使用 `shlex.join` 显示，执行时使用 argv 列表，不拼 shell 字符串。
- 非 TTY 下 `--menu` 仍返回用法错误；无参数非 TTY 行为不变。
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
