# T27-PAO_STAGE_SYNC 状态

- 状态：进行中（R0）
- ARES 基线：`ARES2026@d9745854e`（2026-12-25）
- 任务：`T27-PAO_STAGE_SYNC`
- 依赖：`T23-PAO_PROJECTION`、`T24-PAO_PROPERTIES`、`T26-PYTHON_INPUT_API`

## 当前结果

- 已确认 ARES2026 当前 125 个 PAO 字段名和默认值与 `ares/vocabulary.py` 一致。
- 已发现阶段规则缺口：`pao_sparse` 仍被当作 run-only；`pao_hrs_full_fft` 和模型变换
  没有被识别为 standalone post-processing；`pao_mode = files` 的触发条件仍只检查性质
  任务。
- 尚未修改生产代码。

## 计划

1. 在 `ares/pao.py` 增加 post-processing、模型变换和 standalone 判定。
2. 调整 `PAO_RUN_ONLY_KEYS`、`pao_has_property_tasks`、`merge_pao_properties` 和
   `validate_pao_model_intent`。
3. 在 `tests/test_pao_properties.py` 增加阶段组合测试。
4. 更新 T23/T24 设计和 ARES 基线说明。

## 主要文件

- `src/ares_tools/ares/pao.py`
- `tests/test_pao_properties.py`
- `docs/architecture/T24_PAO_PROPERTIES.md`
- `docs/architecture/T23_PAO_PROJECTION.md`
- `docs/architecture/T27_PAO_STAGE_SYNC.md`

## 恢复点

- 下一步先写失败测试，再改阶段规则；完成实现后补充状态和测试证据。
