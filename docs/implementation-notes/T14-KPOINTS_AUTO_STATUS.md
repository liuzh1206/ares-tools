# T14-KPOINTS_AUTO 状态

- 任务：`T14-KPOINTS_AUTO`
- 分支：`main`（按用户要求直接在主分支完成）
- 基线：`512fe30`
- 当前阶段：R0（进行中）
- 第一个未完成阶段：R1
- 设计：[T14-KPOINTS_AUTO 设计](../architecture/T14_KPOINTS_AUTO.md)
- 测试矩阵：[T14-KPOINTS_AUTO 测试](../testing/T14-KPOINTS_AUTO_TESTING.md)
- 开放问题：[T14-KPOINTS_AUTO 开放问题](../open-questions/T14-KPOINTS_AUTO_OPEN_QUESTIONS.md)

## 阶段表

| 阶段 | 内容 | 前置 | 退出条件 | 状态 |
| --- | --- | --- | --- | --- |
| R0 | 设计、ASE/pbc/分段策略和测试计划 | `main` 基线 | 设计冻结 | 进行中 |
| R1 | `ase_auto_path`、CLI、warning 和测试 | R0 | 目标测试通过，任务文档同步 | 待开始 |
| R2 | 契约文档同步、完整检查、验收记录 | R1 | 全部验收行有证据，工作树干净 | 待开始 |

## 依赖

- `T13-KPOINTS_GENERATE`：已有的 `line` 片段、手动路径和 CLI/输出保险。
- `T03-STRUCTURES`：`ares.cell` 结构读取。
- `ase`：基础依赖；只在 `ase_auto_path` 分支导入。
- `core/fs.py`：输出覆盖保护和原子写入。

## 当前范围与缺口

- 尚未实现 ASE 自动路径；`kpoints generate` 尚未注册 `--auto-path`/`--pbc`/`--structure`。
- 本任务只支持 ASE 默认路径的第一段连续路径，不拼接断点，不做 primitive 标准化。

## 已决定

- 自动路径只用于 `line` 模式；`--pbc` 显式指定周期方向，默认 `1 1 1`。
- ASE 默认路径含逗号分隔多段时，采用第一段并打印 warning；不拼接断点。
- 非默认 `pbc` 打印 warning；磁空间群不在范围。
- 不保留 `seekpath`；不把 ASE 用 optional extra 或退出码 6。

## 下一步

R1 实现 `ase_auto_path`、CLI 选项、warning、源文件保护和测试。
