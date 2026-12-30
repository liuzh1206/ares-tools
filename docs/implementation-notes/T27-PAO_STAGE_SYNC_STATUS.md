# T27-PAO_STAGE_SYNC 状态

> T41（2026-12-30）已按 ARES2026 删除 `pao_mode`/`pao_output`，阶段改由入口选择；
> 本文件中的模式字段属于 T27 历史记录。

- 状态：已完成（R1）
- ARES 基线：`ARES2026@d9745854e`（2026-12-25）
- 任务：`T27-PAO_STAGE_SYNC`
- 依赖：`T23-PAO_PROJECTION`、`T24-PAO_PROPERTIES`、`T26-PYTHON_INPUT_API`

## 实现结果

- `ares/vocabulary.py`：已确认 ARES2026 当前 125 个 PAO 字段名和默认值与
  `ARES2026@d9745854e` 一致，无需改动词表。
- `ares/pao.py`：新增 post-processing、模型变换和 standalone 判定；`pao_sparse` 不再
  作为 run-only 字段删除；`pao_hrs_full_fft` 和模型变换可作为 files 模式触发条件；
  projection/U-V 拒绝 standalone post-processing。
- `merge_pao_properties`：按 ARES 当前 files 规则检查性质任务、非默认模型变换或
  `pao_sparse` 至少一项；保留来源 `pao_sparse`。
- `validate_pao_model_intent`：拒绝 `pao_mode = files`、非默认 `pao_sparse`、模型变换、
  `pao_adaptive` 和 `pao_position_dipoles`；保持原有 U/V 和 property-task 拒绝规则。
- `tests/test_pao_properties.py`：新增 22 个阶段组合测试，全量 `795 passed`。

## 验证

- 目标测试：`tests/test_pao_properties.py`，35 passed。
- 全量测试：795 passed。
- `ruff check .` 和 `ruff format --check .` 通过。

## 主要文件

- `src/ares_tools/ares/pao.py`
- `tests/test_pao_properties.py`
- `docs/architecture/T24_PAO_PROPERTIES.md`
- `docs/architecture/T23_PAO_PROJECTION.md`
- `docs/architecture/T27_PAO_STAGE_SYNC.md`

## 后续

- CLI/菜单仍未暴露 `pao_sparse`、`pao_hrs_full_fft` 和模型变换；Python API 和直接 TOML
  可以使用这些字段。
- `pao_sparse = load` 的细粒度限制仍由 ARES 检查，见 T27-OQ-04。
