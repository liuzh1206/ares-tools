# T10-CONFIG_DERIVE 开放问题

- 任务：`T10-CONFIG_DERIVE`
- 当前阶段：R1（待开始）
- 设计：[T10-CONFIG_DERIVE 设计](../architecture/T10_CONFIG_DERIVE.md)

当前无阻塞实现的开放问题。R0 已冻结以下实现选择：

| 编号 | 问题 | 决定 |
| --- | --- | --- |
| CFD-Q1 | derive 的输出默认名 | 当前目录 `ares.toml`，覆盖需 `--force` |
| CFD-Q2 | k 点/光学片段的形式 | 文件路径，只含一个对应顶层节 |
| CFD-Q3 | 路径是否重写 | `STRUCT`/`PPDIR`/`VPAIRS` 按输出 TOML 目录重写 |
| CFD-Q4 | optics 配置是否生成 | 保留；T07 数据提取和 T08 光学绘图仍跳过 |
