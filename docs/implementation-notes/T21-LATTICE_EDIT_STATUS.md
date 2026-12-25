# T21-LATTICE_EDIT 状态

- 任务：`T21-LATTICE_EDIT`
- 分支：`feat/t21-lattice-edit`
- 当前阶段：已完成（R2）
- 第一个未完成阶段：无
- 设计：[T21-LATTICE_EDIT 设计](../architecture/T21_LATTICE_EDIT.md)
- 测试矩阵：[T21-LATTICE_EDIT 测试](../testing/T21-LATTICE_EDIT_TESTING.md)
- 开放问题：[T21-LATTICE_EDIT 开放问题](../open-questions/T21-LATTICE_EDIT_OPEN_QUESTIONS.md)

## 阶段表

| 阶段 | 内容 | 前置 | 退出条件 | 状态 |
| --- | --- | --- | --- | --- |
| R0 | 设计、写回/操作/约束契约、测试矩阵 | `main` 基线 | 设计冻结 | 已完成 |
| R1 | 写回、结构编辑、CLI/菜单、vc-relax 约束和测试 | R0 | 目标测试通过，任务文档同步 | 已完成 |
| R2 | 契约文档同步、完整检查和验收记录 | R1 | 全部验收行有证据，工作树干净 | 已完成 |

## 依赖

- 前置：`T02-VOCABULARY`、`T03-STRUCTURES`、`T09-CONFIG_INIT`、`T10-CONFIG_DERIVE`、
  `T20-INTERACTIVE_MENU`。
- 后续消费方：后续结构/输入任务可复用 `write_structure` 和结构编辑操作。

## 已决定

- 写回格式按 ARES `.cell` 实际写出格式；全自由原子省略运动标志。
- 超胞和固定原子由本包维护；ASE 只用于真空层/居中的几何中枢。
- `align-z` 是二维材料沿 c 轴居中，不是旋转晶格。
- 真空厚度按每侧 Å 计，默认沿 c 轴，可选 a/b/c；固定原子方向支持任意 `xyz` 组合。
- 非 vc-relax 任务拒绝 `--cell-dofree`；生成 TOML 使用词表数字编码。

## 实现结果

- `src/ares_tools/ares/structures.py`：新增 `ANGSTROM_TO_BOHR`、`render_structure`、
  `write_structure`；保留物种分组和逐轴运动标志，默认拒绝覆盖。
- `src/ares_tools/ares/structure_edit.py`：新增 `supercell`、`fix_atoms`、`vacuum`、
  `align_z` 和选择器/方向解析；真空层每侧增加厚度，`--axis` 可选 a/b/c，`align-z` 只居中。
- `src/ares_tools/cli/main.py`：新增 `structure supercell|fix|vacuum|align-z`。
- `src/ares_tools/cli/menu.py`：`Structure editing` 改为状态化菜单，先选 `Structure file`，
  当前结构文件持续显示；四个结构操作也各自使用带参数摘要的状态化表单。菜单默认输出为
  `supercell.cell`、`fix.cell`、`vacuum.cell`、`center.cell`。菜单项顺序保持 Input file
  generation、Structure editing、Run inspection、Bands、DOS、配置工具、Help、Version。
- `src/ares_tools/ares/config.py`、`cli/main.py`、`cli/menu.py`：新增 vc-relax
  `--cell-dofree`，仅在 vc-relax 目标生效。
- 测试：`tests/test_structure_edit.py` 10 passed、`tests/test_structure_cli.py` 5 passed、
  `tests/test_cli.py` 40 passed；全量 `713 passed`；ruff 通过。

任务已关闭，不再需要恢复。
