# T43-PAO_MINIMAL_INPUT 状态

- 任务分支：`feat/pao-minimal-input`
- 基线分支/提交：`feat/input-driven-menus` / `ebe9e72`（含 T42；`main@eb753f9`）
- ARES 基线：`ARES2026@feef85f2f`
- 来源设计：[T43-PAO_MINIMAL_INPUT](../architecture/T43_PAO_MINIMAL_INPUT.md)
- 当前阶段：已完成（R1–R2）
- 首个未完成阶段：无

## 范围

- `pao properties`/`build_pao_config`/`generate_pao_config` 输出最小 ares-pao 输入：
  `[control]` 只含 prefix/outdir，`[pao]` 含性质任务，需要时补 line `[kpoints]`。
- 来源 outdir 重定位到输出目录；快照路径覆盖保护。
- 最小 PAO 输入的 line k 点检查不误报。
- 测试和用户/设计文档更新。

## 非目标

- 改变 `pao projection`/`pao uv`/`ares pao` 的生成形态。
- 改变 ARES 的输入读取或 PAO 结果后处理。
- 新增 PAO 字段、运行 ARES、最小/分层输入的快照内容解析。

## 现状

`_prepare_pao_config` 只构建 `[control]` prefix/outdir 和 `[pao]`，在 `pao_bands` 时读取
来源或最小来源快照的 line `[kpoints]`；来源 outdir 按输出目录重定位；输出拒绝覆盖来源
输入和 `<outdir>/<prefix>.input.toml` 快照。`config check`/`AresInput.validate()` 接受
无 species 的最小 PAO 输入，最小 line 能带路径不产生错误任务 warning。

## 已冻结约定

- 只写 `[control]` prefix/outdir、`[pao]`、必要的 `[kpoints]`。
- 来源缺省 prefix/outdir 使用 `ares`/`./`，并相对来源/输出输入目录正确重定位。
- 仅 `pao_bands` 需要 `[kpoints]`；优先来源 line 路径，最小来源可读取快照 line 路径；非 line
  或缺失则报错。
- 输出不得覆盖来源快照路径。
- 最小 PAO 输入在 `config check` 中接受 line k 点，不产生错误任务 warning。
- 最小 PAO 输入不要求 `[[SPEC]]`，由快照提供上下文。

## 阶段

| 阶段 | 交付物 | 前置 | 退出条件 | 状态 |
| --- | --- | --- | --- | --- |
| R0 | 设计、状态、测试矩阵、开放问题、任务表和索引 | T42 | 范围和约定明确；仅文档 | 已完成 |
| R1 | 最小生成、路径重定位、k 点判定、覆盖保护、检查规则和测试 | R0 | 生成形态、k 点、outdir、保护和验证通过 | 已完成 |
| R2 | T24/USAGE/PYTHON_API/README/发布说明、全量验证 | R1 | pytest/ruff 全绿，文档一致 | 已完成 |

## 验证结果

- `pytest -q`：1114 passed。
- `ruff check .`、`ruff format --check .`：通过。
- 覆盖：最小输出形态、prefix/outdir 默认与重定位、来源和快照 line k 点、非 line/缺失
  报错、快照覆盖保护、丢弃块未知字段、最小输入的本地检查与 `AresInput.validate()`。

## 恢复入口

任务已完成。后续若 ARES2026 改变 `ares-pao` 的输入读取或快照规则，先更新
[T43-PAO_MINIMAL_INPUT](../architecture/T43_PAO_MINIMAL_INPUT.md) 和本记录。任务分支保留
T41/T42 的全部提交。
