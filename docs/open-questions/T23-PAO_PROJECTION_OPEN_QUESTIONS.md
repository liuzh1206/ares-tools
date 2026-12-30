# T23-PAO_PROJECTION 开放问题

> T41（2026-12-30）已按 ARES2026 删除 `pao_mode`/`pao_output`；本文件中的模式决定
> 属于历史记录。

- 阶段：任务已完成（R2）
- 结论：R1 前无阻塞项。

## 已决定

### T23-OQ-01：PAO 输入入口

- 决定：`pao projection`/`pao uv` 从 SCF 生成原模型输入；`nscf --task nscf --attach-pao`
  在 NSCF 输入附加 `[PAO]`；任意 `--pao-*` 选项对 NSCF 隐含附加。
- 影响：T23 的规则现在通过 `pao` 三阶段入口和 `nscf --attach-pao` 提供；`config derive` 已移除。

### T23-OQ-02：`pao_mode`

- 决定：T23 只生成 `pao_mode="run"`；PAO 性质计算由 T24 的 `pao properties` 生成 ares-pao 输入。
- 影响：不在 T23 暴露 `pao_mode` 选项，避免混入独立 `ares-pao` 性质输入。

### T23-OQ-03：PAO 性质计算范围

- 决定：T23 只生成投影/模型组装和 ACBN0/EACBN0 的输入；不生成 PAO 性质计算，包括
  `pao_optics`、`pao_transport`、DOS/H(k) 等（这些由 T24 的独立入口生成）。
- 说明：ARES 原生 optics 是 T22，与 PAO optics 不是同一套输入。
- 影响：`pao_interp` 仍可单独设置，但不会自动为其他性质输出打开。

### T23-OQ-04：来源输出检查

- 决定：`pao` 目标的源 SCF 明确 `save_wfc=false`/`save_eigen=false` 时拒绝；
  `nscf` 附加路径不继承源 `[OUT]`，目标 `[OUT]` 基础显式保留 ARES 组装所需的
  `SAVEWFC`/`SAVEEIG`；PAO 目标本身不写 `[OUT]`。
- 影响：PAO 模型和 NSCF 附加路径分别保留自己的输出约束。

### T23-OQ-05：PAO 目标的 NBND

- 决定：`pao projection`/`pao uv` 和 `nscf --attach-pao` 支持 `--nbnd N`；projection/U/V
  菜单表单提供可选 NBND 字段。
- 理由：固定势目标未指定 NBND 时会提示检查空带数，菜单必须有对应设置项才能消除 warning。
- 影响：PAO 目标可以直接设置目标 NBND；未给出时沿用源值或 ARES 默认。
