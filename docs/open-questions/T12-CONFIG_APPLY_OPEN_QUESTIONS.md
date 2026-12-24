# T12-CONFIG_APPLY 开放问题

- 任务：`T12-CONFIG_APPLY`
- 当前阶段：R1（待开始，仅完成 R0 文档）
- 设计：[T12-CONFIG_APPLY 设计](../architecture/T12_CONFIG_APPLY.md)

当前无阻塞实现的开放问题。R0 已冻结：

| 编号 | 问题 | 决定 |
| --- | --- | --- |
| CFA-Q1 | 目标/片段默认位置 | 都必须显式给出；不查找全局默认配置，不自动生成默认配置 |
| CFA-Q2 | 未知/复杂片段 | 只接受简单顶层 table；未知 section/字段保留并 warning |
| CFA-Q3 | 文本保留 | 只替换目标简单 section；未触及文本、注释和顺序保留 |
| CFA-Q4 | 安全写入 | 有变化才备份；`.bak` 或编号备份独占创建；dry-run 不写 |
