# T23-PAO_PROJECTION 状态

- 任务：`T23-PAO_PROJECTION`
- 分支：`feat/t23-pao-projection`
- 当前阶段：R0
- 第一个未完成阶段：R1
- 设计：[T23-PAO_PROJECTION 设计](../architecture/T23_PAO_PROJECTION.md)
- 测试矩阵：[T23-PAO_PROJECTION 测试](../testing/T23-PAO_PROJECTION_TESTING.md)
- 开放问题：[T23-PAO_PROJECTION 开放问题](../open-questions/T23_PAO_PROJECTION_OPEN_QUESTIONS.md)

## 阶段表

| 阶段 | 内容 | 前置 | 退出条件 | 状态 |
| --- | --- | --- | --- | --- |
| R0 | 设计、字段/约束/命令契约、测试矩阵 | `feat/t22-optics-input` 基线 | 设计冻结 | 进行中 |
| R1 | PAO 词表、SCF/NSCF 输入、U/V 选项、菜单和测试 | R0 | 目标测试通过，任务文档同步 | 未开始 |
| R2 | 契约文档同步、完整检查和验收记录 | R1 | 全部验收行有证据，工作树干净 | 未开始 |

## 依赖

- 前置：`T02-VOCABULARY`、`T10-CONFIG_DERIVE`、`T20-INTERACTIVE_MENU`。
- T24-PAO_STANDALONE 按用户要求暂不实现；T23 不生成 `pao_mode="files"`.

## 已决定

- `--task pao` 从 SCF 生成主程序模型输入；`--task nscf --attach-pao` 在 NSCF 输入附加 PAO。
- 只生成 `pao_mode="run"`；`files` 留给暂不实现的 T24。
- 直接 PAO 参数覆盖/合入目标 `[PAO]`；不改变源态参数。
- 源 `disk_io="none"` 拒绝；`pao` 目标拒绝源显式禁用 WFC/eigen。
- `pao_hk`/`pao_dos` 自动置 `pao_interp=true`；eACBN0 需要 ACBN0 和 V 来源。
