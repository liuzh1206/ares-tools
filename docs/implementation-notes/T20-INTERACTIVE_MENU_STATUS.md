# T20-INTERACTIVE_MENU 状态

- 任务：`T20-INTERACTIVE_MENU`
- 分支：`main`（按用户要求直接在主分支完成）
- 当前阶段：已完成（R4）
- 设计：[T20-INTERACTIVE_MENU 设计](../architecture/T20_INTERACTIVE_MENU.md)
- 测试矩阵：[T20-INTERACTIVE_MENU 测试](../testing/T20-INTERACTIVE_MENU_TESTING.md)
- 开放问题：[T20-INTERACTIVE_MENU 开放问题](../open-questions/T20-INTERACTIVE_MENU_OPEN_QUESTIONS.md)

## 阶段表

| 阶段 | 内容 | 状态 |
| --- | --- | --- |
| R0 | 菜单树、状态模型、刷新规则和测试计划 | 已完成 |
| R1 | 菜单引擎、全部一级/二级入口、`SCF/relax input generation` 状态化流程 | 已完成 |
| R2 | 测试、用户文档和任务记录 | 已完成 |
| R3 | Bands/DOS 表单补充定位字段、dat/宽表/Fermi 和绘图文件字段 | 已完成 |
| R4 | Source SCF 自动填充菜单可改字段；自动值不显示为用户设置色 | 已完成 |

## 实现结果

- `cli/menu/` 提供 `MenuNode`/`MenuItem`、编号导航、命令预览、错误后返回菜单和退出处理。
- 当前一级菜单顺序为 SCF/relax input generation、NSCF / PAO input generation、ARES-EPC
  input generation、Structure editing、Run inspection、Bands、DOS/PDOS、PAO results
  extraction / plotting、Optics、ARES-EPC results、Configuration check / apply、Help、
  Version。
- 固定势输入表单用 Calculation 选择 nscf/bands/dos/pdos/optics，K-points 直接设置
  mode/参数，保留 Source SCF、Output、NBND、PAO 附加和 optics 设置。
- `SCF/relax input generation` 使用 `ConfigInitDraft` 和 `KPointDraft` 保留跨菜单设置，最后统一
  生成 argv；k 点使用直接模式参数，不依赖片段或 `kpoints generate`。
- `NSCF / PAO input generation` 菜单直接提供 projection、U/V solve、properties 三个状态化表单：
  前两者直接编辑 PAO 参数，properties 按编号多选 ares-pao 性质任务，支持 `1 2 3` 和 `2 4-6`；不使用 PAO 片段。
- 所有编号菜单和表单摘要区域在 TTY 下用 ANSI 清除固定区域并重绘；非 TTY 退化为普通重打印。
- 任意输入提示支持 `:b` 返回上一级、`:q` 退出菜单；返回会恢复当前字段编辑前的草稿，
  已确认的其他设置保留。命令确认中的 `:b` 等同取消；顶层菜单的 `:b` 退出。
- 菜单启动时在动态刷新区上方打印一次固定快捷键提示行 `At any prompt: :b back, :q quit`，
  后续表单和提示重绘不清除也不重复打印。
- 菜单动作只调用 `main(argv)`；业务命令成功后退出菜单，失败/取消留在当前表单并保留草稿。
- 输入生成命令（SCF/relax、NSCF、PAO）执行前确认；确认时显示最终命令和 `--dry-run` 预检
  warning，有 warning 默认 `[y/N]`，无 warning 默认 `[Y/n]`；warning 不阻止生成。取消后
  回到当前表单并保留设置。
- 命令预览以 `>>> ` 开头，带选项的命令按多行形式显示；CLI 失败诊断以 `!!! ERROR ` 开头，
  Hint 缩进为 `    HINT `；
  成功时的 warning 以 `*** WARNING ` 开头，`HINT` 行继承所属错误/警告的颜色。下一次执行前
  清除旧命令/诊断块，成功时只有确认后的命令输出保留在终端。
- 菜单清除命令/表单块时按终端列宽计算实际显示行数；长 HINT 和 CJK 字符折行后仍能正确清除，
  重试不会残留重复的 `>>>` 首行。
- 交互终端下超长 `ERROR`/`WARNING`/`HINT` 按词换行，续行缩进分别对齐消息正文起始列
  （10/12/9 列）；非 TTY 保持整行原文。
- 交互终端下用基础 ANSI SGR 给命令/错误/warning 整行上色；字段和 `Current settings` 摘要中，
  必填未设置红色、用户已设置绿色、默认不染色；用户把默认字段改成显式值后也绿色。非 TTY、
  `NO_COLOR`、`CLICOLOR=0`、`TERM=dumb` 自动关闭颜色，不依赖第三方库。
- 表单级校验错误先保存在屏幕提示区，在表单头部以红色 `!!! ERROR` 显示，下一行以
  `    HINT` 给出应进入的菜单编号/字段；接受有效输入或重新执行时清除，不会在下一次重绘前
  消失，也不会永久残留。CLI 的 Hint 会按 flag/关键词映射到当前表单或上一层菜单的编号；
  无法识别时列出当前可修改的编号列表。
- Help/Version 执行后返回菜单。
- 选择项支持数字和唯一前缀输入；泛函/杂化泛函和 XC backend 等枚举使用编号列表；必填项
  设置前以红色显示，设置后显示绿色；摘要中的默认值显示实际内容并标注 `(default)`。
- 所有提示输入校验格式和范围；三数值字段必须恰好三个数；提示/错误使用固定提示区域并在
  下一个提示时覆盖。
- 选择项分行显示，用户输入从新的一行 `> ` 开始；所有多步骤表单都显示固定的
  `Current settings` 块，命令失败时保留设置并留在当前表单。
- Bands/DOS 的提取和绘图表单提供 Config、Prefix、Outdir、File；提取表单还提供 `dat`
  格式、宽表和相对 Fermi 设置，DOS plot 也提供 File。
- 设置 Config/Directory 后自动填入可识别的 Prefix；目录匹配多个 Prefix 且未手动指定时，
  Prefix 字段和摘要显示错误色。
- 菜单从 Source SCF 自动填入可改的 K-points/NBND；自动读到的值保持默认色，手动设置后
  才变绿，未显示的源态参数仍由生成器保留为大写。
- bands 从 SCF 生成时，K-points 字段和摘要保持 warning 色直到用户手动设置。
- 测试：`tests/test_cli.py` 为 `100 passed`；全量：`1165 passed`；ruff 检查通过。
