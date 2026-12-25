# T31-NOTE_SEVERITY 状态

- 状态：进行中（R0）
- 任务：`T31-NOTE_SEVERITY`

## 当前结果

- 已定位到 `ase_auto_path` 的 two 条路径说明和 CLI 的 `arestools: warning:` 输出。
- 菜单 `_execute` 只识别 warning 前缀，并据此决定 `[y/N]` 默认值。

## 计划

1. 将自动路径说明改为 note 列表并新增 CLI note 前缀。
2. 菜单预检收集 note，显示 `*** NOTE`，不参与 warning 默认值。
3. 增加 CLI 和菜单 note 测试。
