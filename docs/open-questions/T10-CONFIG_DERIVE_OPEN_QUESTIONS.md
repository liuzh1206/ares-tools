# T10-CONFIG_DERIVE 开放问题

- 任务：`T10-CONFIG_DERIVE`
- 当前阶段：已完成（R2）；CLI 入口已由 T25 移除
- 说明：以下决定记录内部派生规则；`config derive` 命令行不再提供。
- 设计：[T10-CONFIG_DERIVE 设计](../architecture/T10_CONFIG_DERIVE.md)

当前无阻塞实现的开放问题。R0 已冻结以下实现选择：

| 编号 | 问题 | 决定 |
| --- | --- | --- |
| CFD-Q1 | derive 的默认输入/输出名 | 输入依次查找 `scf.toml`、`ares.toml`；固定势源必须 SCF、自包含源任意；输出 `<task>.toml`；覆盖需 `--force` |
| CFD-Q2 | k 点/光学片段的形式 | 文件路径，只含一个对应顶层节 |
| CFD-Q3 | 路径是否重写 | `STRUCT`/`PPDIR`/`VPAIRS` 按输出 TOML 目录重写 |
| CFD-Q4 | optics 配置是否生成 | 保留；T07 数据提取和 T08 光学绘图仍跳过 |
