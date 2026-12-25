# T22-OPTICS_INPUT 测试矩阵

- 状态：已完成（R2）
- 设计：[T22-OPTICS_INPUT 设计](../architecture/T22_OPTICS_INPUT.md)

| 验收项 | 内容 | 证据 | 状态 |
| --- | --- | --- | --- |
| OPTI-A1 | 词表与单位 | `test_optics_accepts_current_lowercase_fields`、`test_optics_rejects_legacy_source_fields`、`test_optics_current_fields_and_legacy_rejection` | Passed |
| OPTI-A2 | 直接参数 | `test_optics_direct_parameters_merge_and_validation`、`test_cli_direct_optics_parameters` | Passed |
| OPTI-A3 | fragment 兼容 | `test_optics_direct_parameters_merge_and_validation`、`test_cli_direct_optics_parameters` | Passed |
| OPTI-A4 | 任务边界 | `test_optics_direct_parameters_merge_and_validation` | Passed |
| OPTI-A5 | 菜单 | `test_menu_derive_optics_direct` | Passed |
| OPTI-A6 | 配置检查 | `test_optics_current_fields_and_legacy_rejection` | Passed |
| OPTI-A7 | 质量门 | 全量 pytest、ruff check、ruff format --check | Passed |

## 执行证据

- `tests/test_config_derive.py`、`tests/test_config_derive_cli.py`：`65 passed`。
- `tests/test_config_check.py`：`64 passed`。
- `tests/test_cli.py`：`57 passed`。
- 全量测试：`730 passed`。
- `ruff check .`：`All checks passed!`。
- `ruff format --check .`：`165 files already formatted`。
