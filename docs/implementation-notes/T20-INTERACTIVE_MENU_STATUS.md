# T20-INTERACTIVE_MENU 状态

- 任务：`T20-INTERACTIVE_MENU`
- 分支：`main`（按用户要求直接在主分支完成）
- 当前阶段：已完成（R2）
- 设计：[T20-INTERACTIVE_MENU 设计](../architecture/T20_INTERACTIVE_MENU.md)
- 测试矩阵：[T20-INTERACTIVE_MENU 测试](../testing/T20-INTERACTIVE_MENU_TESTING.md)
- 开放问题：[T20-INTERACTIVE_MENU 开放问题](../open-questions/T20-INTERACTIVE_MENU_OPEN_QUESTIONS.md)

## 阶段表

| 阶段 | 内容 | 状态 |
| --- | --- | --- |
| R0 | 菜单树、状态模型、刷新规则和测试计划 | 已完成 |
| R1 | 菜单引擎、全部一级/二级入口、`Input file generation` 状态化流程 | 已完成 |
| R2 | 测试、用户文档和任务记录 | 已完成 |

## 实现结果

- `cli/menu.py` 提供 `MenuNode`/`MenuItem`、编号导航、命令预览、错误后返回菜单和退出处理。
- 一级菜单第一项为 Input file generation，之后为 Run inspection、Bands、DOS/PDOS、
  Create from existing config / check / apply、PAO input generation、Help、Version。
- `Input file generation` 使用 `ConfigInitDraft` 和 `KPointDraft` 保留跨菜单设置，最后统一
  生成 argv；k 点使用直接模式参数，不依赖片段或 `kpoints generate`。
- 顶层 `PAO input generation` 提供 projection、U/V solve、properties 三个状态化表单：
  前两者直接编辑 PAO 参数，properties 按编号多选 ares-pao 性质任务，支持 `1 2 3` 和 `2 4-6`；不使用 PAO 片段。
- 所有编号菜单和表单摘要区域在 TTY 下用 ANSI 清除固定区域并重绘；非 TTY 退化为普通重打印。
- 菜单动作只调用 `main(argv)`；业务命令成功后退出菜单，失败/取消留在当前表单并保留草稿。
- 命令预览以 `>>> ` 开头，带选项的命令按多行形式显示；CLI 失败诊断以 `!!! ERROR ` 开头，
  Hint 缩进为 `    HINT `；
  成功时的 warning 以 `*** WARNING ` 开头，`HINT` 行继承所属错误/警告的颜色。下一次执行前
  清除旧命令/诊断块，成功时只有确认后的命令输出保留在终端。
- 交互终端下用基础 ANSI SGR 给命令/错误/warning 整行上色；非 TTY、`NO_COLOR`、`CLICOLOR=0`、`TERM=dumb`
  自动关闭颜色，不依赖第三方库。
- 表单级校验错误先保存在屏幕提示区，在表单头部以红色 `!!! ERROR` 显示，下一行以
  `    HINT` 给出应进入的菜单编号/字段；接受有效输入或重新执行时清除，不会在下一次重绘前
  消失，也不会永久残留。CLI 的 Hint 会按 flag/关键词映射到当前表单或上一层菜单的编号；
  无法识别时列出当前可修改的编号列表。
- Help/Version 执行后返回菜单。
- 选择项支持数字和唯一前缀输入；必填项设置前标注 `(required)`，设置后菜单项显示当前模式；
  摘要中的默认值显示实际内容并标注 `(default)`。
- 所有提示输入校验格式和范围；三数值字段必须恰好三个数；提示/错误使用固定提示区域并在
  下一个提示时覆盖。
- 选择项分行显示，用户输入从新的一行 `> ` 开始；所有多步骤表单都显示固定的
  `Current settings` 块，命令失败时保留设置并留在当前表单。
- 测试：`tests/test_cli.py` 为 `61 passed`；全量：`746 passed`；ruff 检查通过。
