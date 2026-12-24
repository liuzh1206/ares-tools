# T23-PAO_PROJECTION 测试矩阵

- 状态：R0
- 设计：[T23-PAO_PROJECTION 设计](../architecture/T23_PAO_PROJECTION.md)

| 验收项 | 内容 | 证据 | 状态 |
| --- | --- | --- | --- |
| PAO-A1 | 词表 | `[PAO]`/`PAO`、PAO 名称/布尔/枚举规范化 | 待实现 |
| PAO-A2 | SCF→PAO | `CALC=10`、`POTSRC=file`、`PAOMOD=1`、源态保留、拒绝 k 点覆盖 | 待实现 |
| PAO-A3 | NSCF→PAO | `--attach-pao`/PAO 选项附加投影块；NSCF 仍需 k 点；目标仍是 NSCF | 待实现 |
| PAO-A4 | U/V | ACBN0/EACBN0 参数、restart、pair/cutoff、eACBN0 前置和范围 | 待实现 |
| PAO-A5 | 来源/输出约束 | 非 SCF 来源、`disk_io=none`、源显式禁用 WFC/eigen 被拒绝 | 待实现 |
| PAO-A6 | 菜单 | pao 目标或 NSCF 附加 PAO 的提示与等价 argv | 待实现 |
| PAO-A7 | 质量门 | 全量 pytest、ruff check、ruff format --check | 待实现 |
