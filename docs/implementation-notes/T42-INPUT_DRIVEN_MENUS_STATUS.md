# T42-INPUT_DRIVEN_MENUS 状态

- 任务分支：`feat/input-driven-menus`
- 基线分支/提交：`feat/ares-io-sync` / `28fafdf`（含 T41；`main@eb753f9`）
- ARES 基线：`ARES2026@feef85f2f`
- ARES-EPC 基线：`7907333`
- 来源设计：[T42-INPUT_DRIVEN_MENUS](../architecture/T42_INPUT_DRIVEN_MENUS.md)
- 当前阶段：已完成（R1–R5）
- 首个未完成阶段：无

## 范围

- 菜单读取 ARES/ARES-EPC 输入后解析计算状态：计算类型、prefix/outdir、kpoints、nbnd、
  nspin、lspinorb、`[output]`、`[pao]` 和 PAO 最小输入的快照有效视图。
- 按输入打开的功能限制后处理可用 kind；原生 bands/DOS/optics、PAO、EPC 共用同一套状态
  和可用性规则。
- 结果菜单数字多选（`1,2`、`1-3`）、多 kind 执行、PAO/EPC 多结果绘图/提取。
- 输入生成菜单从源回填可编辑设置：NSCF、PAO projection/UV、PAO properties、EPC input。
- CLI：`--kind` 可重复、多 kind 输出命名、PAO/EPC 输入推导 kind、EPC `--config`。
- 文档、测试和全量验证。

## 非目标

- 最小 `ares-pao` 输入生成（T43-PAO_MINIMAL_INPUT 单独立项）。
- 新结果 kind、新数据模型、支持 ARES 其余 PAO response 表。
- 运行 ARES/ARES-EPC、完整科学校验、读取 `.log` 科学数据。
- 改变单 kind 的后处理输出默认行为。
- 复制 ARES 的全部输出/任务校验；只镜像影响本工具选择的规则。

## 依赖

`T05`、`T06`、`T23`、`T24`、`T25`、`T26`、`T37`、`T39`、`T41`。

## 当前缺口

- 结果表单只有单个 kind 选择，不知道输入打开了哪些功能。
- PAO/EPC 没有输入状态解析和最小 PAO 输入快照分层读取。
- 生成表单只回填 NSCF 的 kpoints/NBND，没有回填源 PAO/optics 设置。
- CLI 只有一个 `--kind`，多结果不能一次处理。

## 已冻结约定

- 输入有效时默认选中所有可用 kind；输入缺失/不可解析时沿用旧默认。
- kind 选择支持数字、范围和名称；数字按菜单显示的可用列表编号。
- 多 kind 的 `-o` 表示目录；单 kind 输出语义不变。
- `--file` 只能搭配一个 kind。
- 只列受支持的结果；输入启用但工具不支持的输出不显示。
- PAO/EPC 没有 `--kind` 且存在输入时由输入推导；bands/DOS/optics 保持原默认。
- 菜单读取失败不丢草稿，执行仍由 CLI 给出错误。

## 阶段

| 阶段 | 交付物 | 前置 | 退出条件 | 状态 |
| --- | --- | --- | --- | --- |
| R0 | 设计、状态、测试矩阵、开放问题、任务表和索引 | T41 | 范围、约定和验收明确；仅文档 | 已完成 |
| R1 | `AresInputState`、PAO 快照有效视图、结果可用性模块和测试 | R0 | 状态/可用性表覆盖原生、PAO、EPC、快照和错误边界 | 已完成 |
| R2 | 多 kind CLI、PAO/EPC 输入推导、EPC `--config`、命名与目录规则、测试 | R1 | 单 kind 回归、多 kind 输出和错误路径通过 | 已完成 |
| R3 | 结果菜单数字多选、可用性过滤、状态摘要、菜单测试 | R2 | 菜单只列可用 kind、多选范围和草稿行为通过 | 已完成 |
| R4 | 生成菜单源状态回填、PAO/EPC 表单状态和测试 | R3 | NSCF/PAO/EPC 回填和未显示设置保留通过 | 已完成 |
| R5 | USAGE/设计/README/发布说明、全量验证、验收表收尾 | R4 | pytest/ruff 全绿，文档一致 | 已完成 |

## 恢复入口

R1 实现 `ares/input_state.py` 和 `ares/postprocess.py`；R2 实现多 kind CLI、PAO/EPC
输入推导和 EPC `--config`；R3 实现结果菜单的状态解析、可用性过滤和数字多选；R4 实现
NSCF/PAO/EPC 生成表单的源状态回填；R5 同步文档并完成全量验证。任务分支从
`feat/ares-io-sync@28fafdf` 保持 T41 的全部提交。

## 验证结果

- `pytest -q`：1105 passed。
- `ruff check .`、`ruff format --check .`：通过。
- 覆盖：输入状态解析、原生/PAO/EPC 可用性、PAO 最小输入快照合并、CLI 多 kind 和输出
  命名、PAO/EPC 输入推导、EPC `--config`、结果菜单可用性过滤和数字多选、生成表单源状态
  回填、无效输入和失败保持。
