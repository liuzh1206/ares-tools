# T14-KPOINTS_AUTO 状态

- 任务：`T14-KPOINTS_AUTO`
- 分支：`main`（按用户要求直接在主分支完成）
- 基线：`512fe30`
- 当前阶段：已完成（R2）
- 第一个未完成阶段：无
- 设计：[T14-KPOINTS_AUTO 设计](../architecture/T14_KPOINTS_AUTO.md)
- 测试矩阵：[T14-KPOINTS_AUTO 测试](../testing/T14-KPOINTS_AUTO_TESTING.md)
- 开放问题：[T14-KPOINTS_AUTO 开放问题](../open-questions/T14-KPOINTS_AUTO_OPEN_QUESTIONS.md)

## 阶段表

| 阶段 | 内容 | 前置 | 退出条件 | 状态 |
| --- | --- | --- | --- | --- |
| R0 | 设计、ASE/pbc/分段策略和测试计划 | `main` 基线 | 设计冻结 | 已完成 |
| R1 | `ase_auto_path`、CLI、warning 和测试 | R0 | 目标测试通过，任务文档同步 | 已完成 |
| R2 | 契约文档同步、完整检查、验收记录 | R1 | 全部验收行有证据，工作树干净 | 待开始 |

## 依赖

- `T13-KPOINTS_GENERATE`：已有的 `line` 片段、手动路径和 CLI/输出保险。
- `T03-STRUCTURES`：`ares.cell` 结构读取。
- `ase`：基础依赖；只在 `ase_auto_path` 分支导入。
- `core/fs.py`：输出覆盖保护和原子写入。

## 当前范围与缺口

- `ase_auto_path`、`kpoints generate` 的 `--auto-path`/`--pbc`/`--structure`、warning 和
  结构源保护已实现。
- 本任务只支持 ASE 默认路径的第一段连续路径，不拼接断点，不做 primitive 标准化。

## 已决定

- 自动路径只用于 `line` 模式；`--pbc` 显式指定周期方向，默认 `1 1 1`。
- ASE 默认路径含逗号分隔多段时，采用第一段并打印 warning；不拼接断点。
- 非默认 `pbc` 打印 warning；磁空间群不在范围。
- 不保留 `seekpath`；不把 ASE 用 optional extra 或退出码 6。

## 实现结果（R1）

- `ares/kpoints.py` 增加 `ase_auto_path`：从 `ares.cell` 的 Å 晶格构造 ASE `Cell`，调用
  `Cell.bandpath(pbc=...)`，解析多字符标签，默认使用第一段连续路径并返回 warning。
- `kpoints generate` 增加 `--auto-path`、`--structure`、`--pbc`；拒绝手动/自动路径混用、
  非 line 模式、缺结构/`npoints`、非法 pbc 和非自动路径的结构/pbc 参数。
- stderr 输出多段/非默认 pbc warning；stdout 仍只输出 `[KPTS]` 片段；结构文件受源文件保护。
- T14 目标测试：`tests/test_kpoints_auto.py` 和 `tests/test_kpoints_auto_cli.py` 共
  `14 passed`；全量：`629 passed`。
- R0 提交：`ab000da docs(kpoints): record T14 ASE automatic path design`。
- R1 提交：`d7775fc feat(kpoints): derive automatic paths with ASE`。

## 下一步

任务已关闭；下一任务为 `T15-CI_MATRIX`。
