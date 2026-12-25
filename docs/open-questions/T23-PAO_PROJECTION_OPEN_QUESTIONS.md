# T23-PAO_PROJECTION 开放问题

- 阶段：任务已完成（R2）
- 结论：R1 前无阻塞项。

## 已决定

### T23-OQ-01：PAO 输入入口

- 决定：`--task pao` 从 SCF 生成原模型输入；`--task nscf --attach-pao` 在 NSCF 输入
  附加 `[PAO]`；任意 `--pao-*` 选项对 NSCF 隐含附加。
- 影响：T23 保留 config derive 固定势路径；T24 另提供 `pao projection`、`pao uv`
  作为直接三阶段入口，以及 `pao properties` 作为 ares-pao 性质计算独立入口。

### T23-OQ-02：`pao_mode`

- 决定：T23 只生成 `pao_mode="run"`；PAO 性质计算由 T24 的 `pao properties` 生成 ares-pao 输入。
- 影响：不在 T23 暴露 `pao_mode` 选项，避免混入独立 `ares-pao` 性质输入。

### T23-OQ-03：PAO 性质计算范围

- 决定：T23 只生成投影/模型组装和 ACBN0/EACBN0 的输入；不生成 PAO 性质计算，包括
  `pao_optics`、`pao_transport`、DOS/H(k) 等（这些由 T24 的独立入口生成）。
- 说明：ARES 原生 optics 是 T22，与 PAO optics 不是同一套输入。
- 影响：`pao_interp` 仍可单独设置，但不会自动为其他性质输出打开。

### T23-OQ-04：来源输出检查

- 决定：`--task pao` 的源 SCF 明确 `save_wfc=false`/`save_eigen=false` 时拒绝；
  `--task nscf` 附加路径不继承源 `[OUT]`，由 ARES 自动保存 NSCF WFC/eigen。
- 影响：PAO 模型和 NSCF 附加路径分别保留自己的输出约束。
