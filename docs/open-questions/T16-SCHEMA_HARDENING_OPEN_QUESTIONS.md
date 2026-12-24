# T16-SCHEMA_HARDENING 开放问题

- 任务：`T16-SCHEMA_HARDENING`
- 当前阶段：R1（实现完成，待 R2）
- 设计：[T16-SCHEMA_HARDENING 设计](../architecture/T16_SCHEMA_HARDENING.md)

## 阻塞问题

无。`optics` 由 T07 用户决定跳过，不属于本任务的实现或夹具范围。

## 后续问题

- 如果以后恢复 `T07-EXTRACT_OPTICS`，必须用真实 `.optics.dat` 夹具重新建立 schema 正负例，
  不能复用本任务之外的合成数据。
