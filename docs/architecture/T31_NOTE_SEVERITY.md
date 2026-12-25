# T31-NOTE_SEVERITY 设计

- 状态：已完成（R1）
- 任务：`T31-NOTE_SEVERITY`
- 依据：[自动 k 路径](T14_KPOINTS_AUTO.md)、[交互菜单](T20_INTERACTIVE_MENU.md)
- 依赖：`T14-KPOINTS_AUTO`、`T20-INTERACTIVE_MENU`

## 1. 背景

`ase_auto_path` 把“默认路径有多个断开段、只取第一段”和“使用的 PBC”作为 warning 返回，
CLI 统一打印 `arestools: warning:`。菜单预检把所有 warning 当作需要用户确认的风险，
强制显示 `*** WARNING`/`HINT` 并把确认默认改为 `[y/N]`。

这些路径信息是生成结果的说明，不是配置错误或风险；应显示为 note，不应改变确认默认值。

## 2. 规则

- `ase_auto_path` 返回的路径说明归类为 note。
- CLI 以 `arestools: note: ` 打印说明；不进入 warning 列表。
- 菜单预检显示 `*** NOTE` 和说明文本，不生成 warning 的 `HINT`，也不把确认默认改成
  `[y/N]`。
- 只有 note、没有 warning 时，确认仍为 `[Y/n]`；如果同时存在真正的 warning，仍按 warning
  规则使用 `[y/N]`。
- 其他生成提示（如 `no --nbnd`、源 `[OUT]` 不继承、md 不支持、未知字段）暂不改变级别。

## 3. 验收

- `kpoints generate --auto-path` 的断开段和 PBC 说明使用 `arestools: note:`。
- 菜单预检对仅含 note 的命令显示 `*** NOTE`、不显示 warning HINT、确认默认 `[Y/n]`。
- warning 的既有确认行为不变。
- 全量测试和 Ruff 检查通过。
