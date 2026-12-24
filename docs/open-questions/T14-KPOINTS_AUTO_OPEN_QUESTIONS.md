# T14-KPOINTS_AUTO 开放问题

- 任务：`T14-KPOINTS_AUTO`
- 当前阶段：R1（实现完成，待 R2）
- 设计：[T14-KPOINTS_AUTO 设计](../architecture/T14_KPOINTS_AUTO.md)

## 阻塞问题

无。T14 的分段策略已在 R0 冻结：只采用 ASE 默认路径的第一段，不拼接断点。

## 后续问题

- 是否需要在未来显式输出所有 ASE 分段或支持多段任务，需要另设设计；本任务不猜测映射。
- primitive/standardized cell 转换和磁空间群路径不在本任务范围。
