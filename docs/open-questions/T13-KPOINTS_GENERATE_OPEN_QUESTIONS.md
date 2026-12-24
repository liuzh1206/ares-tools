# T13-KPOINTS_GENERATE 开放问题

- 任务：`T13-KPOINTS_GENERATE`
- 当前阶段：R1（实现完成，待 R2）
- 设计：[T13-KPOINTS_GENERATE 设计](../architecture/T13_KPOINTS_GENERATE.md)

## 阻塞问题

无。T13 的六种明确模式和文件格式已在 R0 设计冻结。

## 后续问题

- `mode = reduced` 的 HNF/commensurability 完整校验是否在后续本地检查任务中增加；本任务
  只做有限性和非奇异矩阵校验，完整语义由 ARES 运行时检查。
- T14 的 ASE 自动路径、`--pbc`、多段默认路径处理和结构输入不在本任务范围。
