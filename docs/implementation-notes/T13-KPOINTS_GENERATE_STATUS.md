# T13-KPOINTS_GENERATE 状态

- 任务：`T13-KPOINTS_GENERATE`
- 分支：`main`（按用户要求直接在主分支完成）
- 基线：`cb088c7`
- 当前阶段：R0（进行中）
- 第一个未完成阶段：R1
- 设计：[T13-KPOINTS_GENERATE 设计](../architecture/T13_KPOINTS_GENERATE.md)
- 测试矩阵：[T13-KPOINTS_GENERATE 测试](../testing/T13-KPOINTS_GENERATE_TESTING.md)
- 开放问题：[T13-KPOINTS_GENERATE 开放问题](../open-questions/T13-KPOINTS_GENERATE_OPEN_QUESTIONS.md)

## 阶段表

| 阶段 | 内容 | 前置 | 退出条件 | 状态 |
| --- | --- | --- | --- | --- |
| R0 | 设计、CLI/文件格式、校验边界和测试计划 | `main` 基线 | 设计冻结 | 进行中 |
| R1 | 六种明确模式、手动 line、reduced 校验、CLI 和测试 | R0 | 目标测试通过，任务文档同步 | 待开始 |
| R2 | 契约文档同步、完整检查、验收记录 | R1 | 全部验收行有证据，工作树干净 | 待开始 |

## 依赖

- `T01-CLI_BASELINE`、`T02-VOCABULARY`、`T03-STRUCTURES`：CLI、ARES 输入词表和结构基础。
- `T11-CONFIG_CHECK`：`config check` 的既有校验框架。
- `ase`：T14 自动路径的基础依赖；T13 不调用 ASE。
- `core/fs.py`：原子写入和覆盖保护。

## 当前范围与缺口

- `ares/kpoints.py` 目前只有模块 docstring；六种生成模式和手动 line 解析尚未实现。
- `kpoints generate` 子命令尚未注册；`config check` 对 `mode = reduced` 暂时直接跳过。
- 本任务不实现 ASE 自动路径；T14 负责 `--auto-path` 和 `--pbc`。

## 已决定

- 输出只包含 `[KPTS]`，统一 ARES 大写名称和数字 `KMODE`。
- 手动路径用 `;` 分隔节点，支持 `label:x,y,z` 或 `x,y,z`；`|` 表示断点并报错。
- explicit 点文件每行四个数，权重严格为正且总和为 1，不自动归一化。
- reduced 的 `KGEN` 为 3×3 有限非奇异矩阵，`KSHIFT` 为三个有限数。
- `config check` 同步 reduced 的本地校验；不计算 IBZ 或 HNF。

## 下一步

R1 实现 `ares/kpoints.py`、`kpoints generate`、`config check` 的 reduced 规则和测试。
