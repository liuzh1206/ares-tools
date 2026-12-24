# T03-STRUCTURES 状态

- 任务：`T03-STRUCTURES`
- 分支：`main`（按用户要求直接在主分支完成）
- 当前阶段：已完成（R2）
- 第一个未完成阶段：无
- 设计：[T03-STRUCTURES 设计](../architecture/T03_STRUCTURES.md)
- 测试矩阵：[T03-STRUCTURES 测试](../testing/T03-STRUCTURES_TESTING.md)
- 开放问题：[T03-STRUCTURES 开放问题](../open-questions/T03-STRUCTURES_OPEN_QUESTIONS.md)

## 阶段表

| 阶段 | 内容 | 前置 | 退出条件 | 状态 |
| --- | --- | --- | --- | --- |
| R0 | 设计、模型/单位约定、夹具计划 | `main` 基线 | 设计冻结 | 已完成 |
| R1 | `Structure`、解析器、夹具、测试 | R0 | 目标测试通过，任务文档同步 | 已完成 |
| R2 | 契约文档同步、完整检查、验收记录 | R1 | 全部验收行有证据，工作树干净 | 已完成 |

## 依赖

- 无前置任务。
- 后续消费方：`T09-CONFIG_INIT`、`T13-KPOINTS_GENERATE`、`T14-KPOINTS_AUTO`。

## 已决定

- 内部晶格与 Cartesian 坐标使用 Bohr；对外提供 Å 只读属性。
- 运动标志始终保留；输入省略时为全部自由。
- 不根据标签推断原子序数；物种标签与物种下标由结构层提供。
- 解析器只读；格式错误使用 `InputError`（退出码 3），文件读取失败使用 `FileIOError`
  （退出码 5）。

## 下一步

任务已关闭，无需恢复；下一任务为 `T04-INSPECT`。

## 实现结果

- `Structure` 冻结 dataclass：Bohr 晶格、物种标签/下标、分数坐标、逐原子逐轴运动标志、
  标题和来源路径；提供 `lattice_angstrom`、`positions_cartesian_bohr`、
  `positions_cartesian_angstrom`、`natoms`。
- `parse_structure`/`read_structure` 按 T03 设计解析 `ares.cell`：空行/注释、单个正缩放、
  可选 `Selective dynamics`、0/1/F/T 运动标志、Direct/Cartesian 转换、详细行号错误。
- 新增 3 个有效夹具和 10 个无效夹具，来源说明见 `tests/fixtures/structures/README.md`。
- R1 提交：`73c1272 feat(structures): implement ares.cell structure reader`。
- 测试：`tests/test_structures.py` 32 项通过，全量 `110 passed`；`ruff check` 和
  `ruff format --check` 通过。
