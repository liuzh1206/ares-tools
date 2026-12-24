# T23-PAO_PROJECTION 开放问题

- 阶段：R0
- 结论：R1 前无阻塞项。

## 已决定

### T23-OQ-01：PAO 输入入口

- 决定：`--task pao` 从 SCF 生成原模型输入；`--task nscf --attach-pao` 在 NSCF 输入
  附加 `[PAO]`；任意 `--pao-*` 选项对 NSCF 隐含附加。
- 影响：没有单独的 `pao input` 命令；与现有 config derive 的固定势路径一致。

### T23-OQ-02：`pao_mode`

- 决定：T23 只生成 `pao_mode="run"`；`files` 由用户要求暂不实现的 T24 处理。
- 影响：不在 T23 暴露 `pao_mode` 选项，避免混入独立 `ares-pao` 文件模式。

### T23-OQ-03：投影输出依赖

- 决定：显式请求 `pao_hk` 或 `pao_dos` 时自动置 `pao_interp=true`；`PAOINT` 可单独设置。
- 影响：不生成 ARES 校验会在 `run` 模式拒绝的“后处理但无插值”输入。

### T23-OQ-04：来源输出检查

- 决定：`--task pao` 的源 SCF 明确 `save_wfc=false`/`save_eigen=false` 时拒绝；
  `--task nscf` 附加路径不继承源 `[OUT]`，由 ARES 自动保存 NSCF WFC/eigen。
- 影响：PAO 模型和 NSCF 附加路径分别保留自己的输出约束。
