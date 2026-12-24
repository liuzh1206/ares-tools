# T11-CONFIG_CHECK 开放问题

- 任务：`T11-CONFIG_CHECK`
- 当前阶段：R1（待开始）
- 设计：[T11-CONFIG_CHECK 设计](../architecture/T11_CONFIG_CHECK.md)

当前无阻塞实现的开放问题。R0 已冻结：

| 编号 | 问题 | 决定 |
| --- | --- | --- |
| CFC-Q1 | 是否调用 ARES | 不调用；保持本地检查，不提供 `--with-ares` |
| CFC-Q2 | 未知字段 | 作为 warning 报告，保留并退出 0（无其他错误时） |
| CFC-Q3 | JSON 输出 | `schema`/`file`/`ok`/`errors`/`warnings`，issue 固定四字段 |
| CFC-Q4 | 默认文件与结果输出 | 默认 `ares.toml`；问题写 stdout，I/O/用法错误写 stderr |
