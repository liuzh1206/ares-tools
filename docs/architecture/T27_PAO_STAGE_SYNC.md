# T27-PAO_STAGE_SYNC 设计

- 状态：已完成（R1）
- 后续更新：T41（2026-12-30）按 ARES2026 删除 `pao_mode`/`pao_output`，阶段由入口
  选择；本文中的模式字段描述属于 T27 历史记录，当前契约以
  [T41-ARES_IO_SYNC](T41_ARES_IO_SYNC.md) 为准。
- 任务：`T27-PAO_STAGE_SYNC`
- 依据：[总体设计](ARES_TOOLS_DESIGN.md)、[软件架构](SOFTWARE_ARCHITECTURE.md)、
  [PAO 投影](T23_PAO_PROJECTION.md)、[PAO 性质](T24_PAO_PROPERTIES.md)、
  [任务拆分](TASKS.md)
- ARES 基线：ARES2026 `d9745854e`（2026-12-25）
- 依赖：`T23-PAO_PROJECTION`、`T24-PAO_PROPERTIES`、`T26-PYTHON_INPUT_API`

## 1. 背景

`ares/vocabulary.py` 已经覆盖 ARES2026 当前的 PAO 字段名、别名和默认值，但
`ares/pao.py` 的阶段划分仍停在较早的语义：

- `pao_sparse` 被当作 run-only 字段，生成 `ares-pao` 性质输入时会被删掉。
- `ares-pao` files 阶段已允许使用 `pao_sparse`、`pao_hrs_full_fft` 和模型变换。
- 当前 ARES 把 `pao_hrs_full_fft`、PAO 性质任务和模型变换都视为 standalone
  post-processing；主程序 `ares` 只提供 PAO 投影/组装，不承担这些工作。
- 当前投影/U-V 阶段只拒绝 PAO 性质任务，没有拒绝 `pao_sparse`、模型变换、
  `pao_adaptive`、`pao_position_dipoles` 等主程序不接受的设置。

本次只同步阶段规则和允许组合，不改字段名、默认值、CLI/菜单参数。

## 2. 对齐的 ARES 规则

- `wants_post_processing`：`pao_hk`、`pao_z2pack`、`pao_hrs_full_fft`，以及已有的
  PAO 性质/模型任务。
- `has_model_transforms`：external Hubbard、电场、磁场、SOC、`pao_j_to_lm`、
  `pao_doubling`、`pao_cut`、`pao_symmetrize` 等字段离开默认值。
- files 阶段至少需要以下一项：
  - `wants_post_processing`；
  - 非默认的模型变换；
  - `pao_sparse` 不是 `off`。
- `requires_standalone_post_processing`：文件模式、非默认 `pao_sparse`、
    post-processing、模型变换、`pao_adaptive`、`pao_position_dipoles`。主程序输入
    不能带这些设置。

模型变换的默认值按 ARES 判定：布尔字段为 `false`，数值字段为 `0.0`，field 为
`[0, 0, 0]`，`pao_doubling` 缺省或 `[1, 1, 1]`，`pao_cut` 缺省或
`[false, false, false]`，`pao_external_hubbard_u` 缺省或全 0。

## 3. AresTools 阶段规则

- `PAO_RUN_ONLY_KEYS` 保留 ACBN0/eACBN0 和 Hubbard-card 等 U/V 字段，不再包含
  `pao_sparse`。
- `pao_has_property_tasks` 继续表示“会触发 PAO post-processing 的任务”，并包含
  `pao_hrs_full_fft`。
- 新增模型变换判定和 standalone 判定；`merge_pao_properties` 按上面的 files 阶段条件
  检查至少一项工作。
- `validate_pao_model_intent` 对 projection/U-V 都拒绝 standalone post-processing；
  继续保留 projection 不能带 U/V 字段、U-V 必须启用 ACBN0/eACBN0 的规则。
- 不复制 ARES 的完整 `PaoConfig` 校验；例如 `pao_sparse = load` 的细粒度限制仍由
  ARES 检查。

## 4. 非目标

- 不新增 PAO 字段、别名或默认值。
- 不增加 CLI/菜单的 PAO 参数；参数暴露仍是 T24/T26 之后单独的任务。
- 不实现 PAO 结果解析、执行或作业提交。
- 不改变组装阶段的完整输入校验。

## 5. 验收

- `merge_pao_properties` 接受仅由 `pao_sparse`、`pao_hrs_full_fft` 或非默认模型变换
  触发的 `files` 输入，并保留 `pao_sparse`。
- 只有默认值的模型变换不会满足 `files` 模式条件。
- projection/U-V 拒绝 standalone post-processing 字段，同时保持原有 U/V 和
  property-task 拒绝规则。
- 原有 773 个测试继续通过，新增 22 个测试覆盖上述组合；全量 795 passed。
