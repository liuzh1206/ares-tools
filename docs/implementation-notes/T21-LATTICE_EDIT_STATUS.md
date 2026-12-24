# T21-LATTICE_EDIT 状态

- 任务：`T21-LATTICE_EDIT`
- 分支：`feat/t21-lattice-edit`
- 当前阶段：R0
- 第一个未完成阶段：R1
- 设计：[T21-LATTICE_EDIT 设计](../architecture/T21_LATTICE_EDIT.md)
- 测试矩阵：[T21-LATTICE_EDIT 测试](../testing/T21-LATTICE_EDIT_TESTING.md)
- 开放问题：[T21-LATTICE_EDIT 开放问题](../open-questions/T21-LATTICE_EDIT_OPEN_QUESTIONS.md)

## 阶段表

| 阶段 | 内容 | 前置 | 退出条件 | 状态 |
| --- | --- | --- | --- | --- |
| R0 | 设计、写回/操作/约束契约、测试矩阵 | `main` 基线 | 设计冻结 | 进行中 |
| R1 | 写回、结构编辑、CLI/菜单、vc-relax 约束和测试 | R0 | 目标测试通过，任务文档同步 | 未开始 |
| R2 | 契约文档同步、完整检查和验收记录 | R1 | 全部验收行有证据，工作树干净 | 未开始 |

## 依赖

- 前置：`T02-VOCABULARY`、`T03-STRUCTURES`、`T09-CONFIG_INIT`、`T10-CONFIG_DERIVE`、
  `T20-INTERACTIVE_MENU`。
- 后续消费方：后续结构/输入任务可复用 `write_structure` 和结构编辑操作。

## 已决定

- 写回格式按 ARES `.cell` 实际写出格式；全自由原子省略运动标志。
- 超胞和固定原子由本包维护；ASE 只用于真空层/居中的几何中枢。
- `align-z` 是二维材料沿 c 轴居中，不是旋转晶格。
- 真空厚度按每侧 Å 计；固定原子方向支持任意 `xyz` 组合。
- 非 vc-relax 任务拒绝 `--cell-dofree`；生成 TOML 使用词表数字编码。

## 下一步

完成 R1：实现写回、四个结构操作、CLI/菜单入口和 vc-relax `cell_dofree`。
