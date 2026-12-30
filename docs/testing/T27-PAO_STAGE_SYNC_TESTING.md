# T27-PAO_STAGE_SYNC 测试

> T41（2026-12-30）已按 ARES2026 删除 `pao_mode`/`pao_output`；本文件的模式行是
> T27 当时的历史证据。

- ARES 基线：`ARES2026@d9745854e`（2026-12-25）
- 目标：验证 AresTools 的 PAO 阶段规则与当前 ARES 的 standalone 判定一致。

## 验收矩阵

| ID | 行为 | 测试 | 结果 |
| --- | --- | --- | --- |
| PSS-A1 | `pao_sparse` 可单独触发 `pao_mode = files` | `test_pao_properties_accept_sparse_only`、`test_pao_properties_preserve_sparse_from_source` | 通过 |
| PSS-A2 | `pao_hrs_full_fft` 触发 files 模式 | `test_pao_properties_accept_hrs_full_fft_only` | 通过 |
| PSS-A3 | 非默认模型变换触发 files 模式 | `test_pao_properties_accept_model_transform_only` | 通过 |
| PSS-A4 | 默认模型变换不触发 files 模式 | `test_pao_properties_reject_default_model_transforms_only` | 通过 |
| PSS-A5 | projection 拒绝 standalone post-processing | `test_pao_model_intent_rejects_standalone_post_processing` | 通过 |
| PSS-A6 | U-V 拒绝 standalone post-processing | `test_pao_model_intent_rejects_standalone_post_processing` | 通过 |
| PSS-A7 | 原有 U/V 和 property-task 拒绝规则保持 | `test_pao_projection_rejects_uv_and_property_fields`、`test_pao_uv_rejects_property_tasks` | 通过 |
| PSS-A8 | 现有性质输入默认值注入和路径重定位保持 | 现有 `tests/test_pao_properties.py` | 通过 |
| PSS-A9 | `pao_sparse = none` 按 off 处理 | `test_pao_properties_treat_sparse_none_as_off` | 通过 |

## 证据

- 目标测试：`tests/test_pao_properties.py`，35 passed。
- 全量测试：795 passed。
- `ruff check .` / `ruff format --check .`：通过；186 files already formatted。
