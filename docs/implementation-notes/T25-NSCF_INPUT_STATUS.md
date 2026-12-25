# T25-NSCF_INPUT 状态

- 任务：`T25-NSCF_INPUT`
- 分支：`dev`（用户要求不新建分支）
- 基线：`92397f7 feat(menu): support ranges in ares-pao task selection`
- 当前阶段：R0
- 首个未完成阶段：R1

## 范围

把 NSCF 输入生成独立为顶层 `arestools nscf` 命令和菜单第二项；菜单第 1、2 项分别改名为
`SCF/relax input generation` 与 `NSCF input generation`。保留
`config derive --task nscf` 兼容路径。

## 排除

- 不运行 ARES；不解析 NSCF 结果。
- 不改变 bands/DOS/PDOS/optics 的生成入口。
- 不改变现有 NSCF 来源约束和 PAO 附加字段的语义。

## 阶段表

| 阶段 | 内容 | 前置 | 退出条件 |
| --- | --- | --- | --- |
| R0 | 设计、命名、兼容决定、测试矩阵、开放问题 | 基线 | 文档冻结并提交 |
| R1 | `nscf` CLI、NSCF 菜单表单、菜单顺序/名称、测试和用户文档 | R0 | 目标测试与全量检查通过 |

## 下一步

R1：实现 `nscf` 命令、NSCF 状态化表单、菜单顺序/名称调整，并同步 T20/T10/T23 文档与测试。
