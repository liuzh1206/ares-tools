# T13-KPOINTS_GENERATE 状态

- 任务：`T13-KPOINTS_GENERATE`
- 分支：`main`（按用户要求直接在主分支完成）
- 基线：`cb088c7`
- 当前阶段：已完成（R2）
- 第一个未完成阶段：无
- 设计：[T13-KPOINTS_GENERATE 设计](../architecture/T13_KPOINTS_GENERATE.md)
- 测试矩阵：[T13-KPOINTS_GENERATE 测试](../testing/T13-KPOINTS_GENERATE_TESTING.md)
- 开放问题：[T13-KPOINTS_GENERATE 开放问题](../open-questions/T13-KPOINTS_GENERATE_OPEN_QUESTIONS.md)

## 阶段表

| 阶段 | 内容 | 前置 | 退出条件 | 状态 |
| --- | --- | --- | --- | --- |
| R0 | 设计、CLI/文件格式、校验边界和测试计划 | `main` 基线 | 设计冻结 | 已完成 |
| R1 | 六种明确模式、手动 line、reduced 校验、CLI 和测试 | R0 | 目标测试通过，任务文档同步 | 已完成 |
| R2 | 契约文档同步、完整检查、验收记录 | R1 | 全部验收行有证据，工作树干净 | 已完成 |

## 依赖

- `T01-CLI_BASELINE`、`T02-VOCABULARY`、`T03-STRUCTURES`：CLI、ARES 输入词表和结构基础。
- `T11-CONFIG_CHECK`：`config check` 的既有校验框架。
- `ase`：T14 自动路径的基础依赖；T13 不调用 ASE。
- `core/fs.py`：原子写入和覆盖保护。

## 当前范围与缺口

- `ares/kpoints.py`、`kpoints generate`、手动 line、reduced 片段和 `config check` reduced
  校验已实现。
- 本任务不实现 ASE 自动路径；T14 负责 `--auto-path` 和 `--pbc`。

## 已决定

- 输出只包含 `[KPTS]`，统一 ARES 大写名称和数字 `KMODE`。
- 手动路径用 `;` 分隔节点，支持 `label:x,y,z` 或 `x,y,z`；`|` 表示断点并报错。
- explicit 点文件每行四个数，权重严格为正且总和为 1，不自动归一化。
- reduced 的 `KGEN` 为 3×3 有限非奇异矩阵，`KSHIFT` 为三个有限数。
- `config check` 同步 reduced 的本地校验；不计算 IBZ 或 HNF。

## 实现结果（R1）

- `ares/kpoints.py` 实现六种模式片段、手动路径、explicit 点文件、reduced 生成矩阵、输出
  渲染和本地校验。
- `kpoints generate` 实现 stdout/文件输出、`--force`、源文件保护、模式专属参数检查和
  `reduced` 支持。
- `config check` 实现 reduced 的 `KGEN`/`KSHIFT` 校验；不计算 HNF、IBZ 或约化点列。
- T13 目标测试：`tests/test_kpoints.py`、`tests/test_kpoints_cli.py` 和
  `tests/test_config_check.py` 共 `102 passed`；全量：`615 passed`。
- R0 提交：`357eb09 docs(kpoints): record T13 k-point generation design`。
- R1 提交：`5951abf feat(kpoints): generate explicit k-point fragments`。

## 下一步

任务已关闭；下一任务为 `T14-KPOINTS_AUTO`。
