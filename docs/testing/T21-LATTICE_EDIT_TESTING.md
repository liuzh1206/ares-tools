# T21-LATTICE_EDIT 测试矩阵

- 状态：R0
- 设计：[T21-LATTICE_EDIT 设计](../architecture/T21_LATTICE_EDIT.md)

| 验收项 | 内容 | 证据 | 状态 |
| --- | --- | --- | --- |
| LATT-A1 | `ares.cell` 写回 | 重新解析后标题、晶格、物种分组、坐标、运动标志一致；全自由省略标志 | 待实现 |
| LATT-A2 | 写回覆盖保护 | 默认拒绝覆盖；输入结构不被写回覆盖；`--force` 可替换指定输出 | 待实现 |
| LATT-A3 | 超胞 | 原子数、晶格、坐标和物种分组正确 | 待实现 |
| LATT-A4 | 固定原子 | 1-based 编号/范围；`x`/`y`/`z` 组合；未选中项保持原标志 | 待实现 |
| LATT-A5 | 真空层/居中 | 每侧厚度、居中、晶胞不变/变化和 c 轴语义正确 | 待实现 |
| LATT-A6 | vc-relax 晶格约束 | `config init`/`derive --cell-dofree` 和菜单；非 vc-relax 拒绝；输出数字枚举 | 待实现 |
| LATT-A7 | CLI/菜单 | 四个 `structure` 子命令、等价命令行、成功退出行为、非 TTY | 待实现 |
| LATT-A8 | 质量门 | 全量 pytest、ruff check、ruff format --check | 待实现 |

## 执行证据

- 基线：`657 passed`（T20 完成时）。
- R0 只创建文档，尚未改生产代码。
