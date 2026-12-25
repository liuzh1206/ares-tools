# T22-OPTICS_INPUT 测试矩阵

- 状态：已完成（R2）
- 设计：[T22-OPTICS_INPUT 设计](../architecture/T22_OPTICS_INPUT.md)

| 验收项 | 内容 | 证据 | 状态 |
| --- | --- | --- | --- |
| OPTI-A1 | 词表与单位 | `test_optics_accepts_current_lowercase_fields`、`test_optics_rejects_legacy_source_fields`、`test_optics_current_fields_and_legacy_rejection` | Passed |
| OPTI-A2 | 直接参数 | `test_optics_direct_parameters_merge_and_validation`、`test_nscf_optics_direct_parameters` | Passed |
| OPTI-A3 | fragment 兼容 | `test_optics_direct_parameters_merge_and_validation`、`test_nscf_optics_fragment_and_no_saveeig` | Passed |
| OPTI-A4 | 任务边界 | `test_optics_direct_parameters_merge_and_validation`、`test_nscf_optics_file_on_non_optics_task` | Passed |
| OPTI-A5 | 菜单 | `test_menu_nscf_optics_direct` | Passed |
| OPTI-A6 | 配置检查 | `test_optics_current_fields_and_legacy_rejection` | Passed |
| OPTI-A7 | 质量门 | 全量 pytest、ruff check、ruff format --check | Passed |

## 执行证据

- `tests/test_config_derive.py`：`51 passed`（内部光学语义）。
- `tests/test_nscf_input.py`：`13 passed`。
- `tests/test_config_check.py`：`64 passed`。
- `tests/test_cli.py`：`75 passed`。
- 全量测试：`761 passed`。
- `ruff check .`：`All checks passed!`。
- `ruff format --check .`：`175 files already formatted`。
