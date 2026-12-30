# T27-PAO_STAGE_SYNC 开放问题

> T41（2026-12-30）已按 ARES2026 删除 `pao_mode`/`pao_output`；本文件中的模式决定
> 属于历史记录。

- ARES 基线：`ARES2026@d9745854e`（2026-12-25）
- 状态：已决

## T27-OQ-01：模型变换的默认值按什么判定

- 决定：按 ARES `has_model_transforms` 的默认值判定；缺省、全 0、`[1, 1, 1]` 和
  `[false, false, false]` 不算非默认变换。
- 理由：阶段判定必须和主程序/独立 `ares-pao` 的路由一致，不能仅看字段是否存在。
- 影响：`merge_pao_properties` 的文件模式触发判断和 projection/U-V 拒绝规则。

## T27-OQ-02：projection/U-V 是否只拒绝 PAO 性质任务

- 决定：拒绝全部 standalone post-processing，包括文件模式、`pao_sparse`、模型变换、
  `pao_adaptive` 和 `pao_position_dipoles`，并继续拒绝 PAO 性质任务。
- 理由：ARES 当前主程序 `ares` 只做投影/组装，`requires_standalone_post_processing`
  为真时由独立 `ares-pao` 处理。
- 影响：projection/U-V 的 stage 校验；不改变 `pao_mode = run` 的完整 ARES 输入检查。

## T27-OQ-03：是否在本任务增加 CLI/菜单参数

- 决定：不增加。`pao_sparse`、`pao_hrs_full_fft` 和其他模型变换在当前 CLI/菜单仍不能
  直接设置；它们可通过 Python API 或直接编辑 TOML 使用。
- 理由：本任务范围是阶段规则和允许组合；CLI/菜单参数暴露是另一个功能范围。
- 影响：T27 不改变 `PAO_PROPERTY_FLAGS` 和菜单编号。

## T27-OQ-04：是否复制 ARES 的全部 `pao_sparse` 规则

- 决定：不复制。只同步阶段分类和 standalone/files 触发条件；`pao_sparse = load` 的
  细粒度组合限制仍由 ARES 检查。
- 理由：工具不替代 ARES 的完整输入校验；完整复制会超出阶段规则范围。
- 影响：AresTools 可能生成仍需 ARES 复查的 `pao_sparse = load` 输入。
