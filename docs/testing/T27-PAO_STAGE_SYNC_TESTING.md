# T27-PAO_STAGE_SYNC 测试

- ARES 基线：`ARES2026@d9745854e`（2026-12-25）
- 目标：验证 AresTools 的 PAO 阶段规则与当前 ARES 的 standalone 判定一致。

## 验收矩阵

| ID | 行为 | 测试 | 结果 |
| --- | --- | --- | --- |
| PSS-A1 | `pao_sparse` 可单独触发 `pao_mode = files` | `test_pao_properties_accept_sparse_and_preserve_it` | 待执行 |
| PSS-A2 | `pao_hrs_full_fft` 触发 files 模式 | `test_pao_properties_accept_hrs_full_fft_only` | 待执行 |
| PSS-A3 | 非默认模型变换触发 files 模式 | `test_pao_properties_accept_model_transform_only` | 待执行 |
| PSS-A4 | 默认模型变换不触发 files 模式 | `test_pao_properties_reject_default_model_transforms_only` | 待执行 |
| PSS-A5 | projection 拒绝 standalone post-processing | `test_pao_model_intent_rejects_standalone_post_processing` | 待执行 |
| PSS-A6 | U-V 拒绝 standalone post-processing | `test_pao_model_intent_rejects_standalone_post_processing` | 待执行 |
| PSS-A7 | 原有 U/V 和 property-task 拒绝规则保持 | `test_pao_projection_rejects_uv_and_property_fields`、`test_pao_uv_rejects_property_tasks` | 待执行 |
| PSS-A8 | 现有性质输入默认值注入和路径重定位保持 | 现有 `tests/test_pao_properties.py` | 待执行 |

## 证据

- 目标测试：待执行
- 全量测试：待执行
- `ruff check .` / `ruff format --check .`：待执行
