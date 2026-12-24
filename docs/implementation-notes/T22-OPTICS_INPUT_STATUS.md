# T22-OPTICS_INPUT 状态

- 任务：`T22-OPTICS_INPUT`
- 分支：`feat/t22-optics-input`
- 当前阶段：R0
- 第一个未完成阶段：R1
- 设计：[T22-OPTICS_INPUT 设计](../architecture/T22_OPTICS_INPUT.md)
- 测试矩阵：[T22-OPTICS_INPUT 测试](../testing/T22-OPTICS_INPUT_TESTING.md)
- 开放问题：[T22-OPTICS_INPUT 开放问题](../open-questions/T22-OPTICS_INPUT_OPEN_QUESTIONS.md)

## 阶段表

| 阶段 | 内容 | 前置 | 退出条件 | 状态 |
| --- | --- | --- | --- | --- |
| R0 | 设计、字段/单位/互斥契约、测试矩阵 | `feat/t21-lattice-edit` 基线 | 设计冻结 | 进行中 |
| R1 | 词表、CLI、菜单、校验和测试 | R0 | 目标测试通过，任务文档同步 | 未开始 |
| R2 | 契约文档同步、完整检查和验收记录 | R1 | 全部验收行有证据，工作树干净 | 未开始 |

## 依赖

- 前置：`T02-VOCABULARY`、`T10-CONFIG_DERIVE`、`T20-INTERACTIVE_MENU`。
- 后续消费方：无；光学提取/绘图仍按 T07/T08 跳过。

## 已决定

- 使用 ARES 当前 Hartree 字段 `omega_max`/`npoints`/`broadening`，拒绝旧 eV 字段。
- 直接参数覆盖已有 `[OPT]` 的对应字段；fragment 仍整体替换。
- 直接参数和 fragment 互斥，且只允许 optics 任务。
