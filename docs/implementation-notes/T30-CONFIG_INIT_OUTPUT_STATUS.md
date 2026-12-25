# T30-CONFIG_INIT_OUTPUT 状态

- 状态：进行中（R0）
- 任务：`T30-CONFIG_INIT_OUTPUT`

## 当前结果

- 已定位到 CLI 默认 `-o ares.toml`、菜单 `ConfigInitDraft.output = "ares.toml"`，以及
  README/USAGE/Python 示例中的 `ares.toml`。
- `config check`、`inspect` 的默认文件设计不在本次范围。

## 计划

1. CLI 省略输出时按任务生成文件名。
2. 菜单按任务显示和计算默认输出。
3. 更新用户文档示例与测试。
