# T29-TOML_RENDERING 状态

- 状态：进行中（R0）
- 任务：`T29-TOML_RENDERING`

## 当前结果

- 已确认当前生成 TOML 使用 `toml.dumps`，双层数组被压成一行。
- 已确认 `config init` 使用 `_INIT_FIELD_COMMENTS` 注释表，`nscf` 派生输出使用纯渲染。
- 注释表缺少 `[OPT]` 和派生输入中出现的部分基础字段。

## 计划

1. 提取共享 TOML 渲染器，双层数组多行输出。
2. 将 `kpoints generate`、配置派生和初始化生成接入共享渲染器。
3. 补齐光学及派生基础字段注释。
4. 增加排版和注释测试，更新架构与任务文档。
