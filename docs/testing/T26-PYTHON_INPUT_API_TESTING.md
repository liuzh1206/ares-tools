# T26-PYTHON_INPUT_API 测试

- 设计：[T26-PYTHON_INPUT_API](../architecture/T26_PYTHON_INPUT_API.md)
- 状态：已完成（R1）

## 测试矩阵

| 编号 | 内容 | 测试 | 状态 |
| --- | --- | --- | --- |
| INPUT-A1 | 模板构造与对象转换 | `test_python_input_creates_missing_blocks`, `test_python_input_from_document_roundtrip`, `test_python_input_template_notices_and_pao_properties` | Passed |
| INPUT-A2 | 路径、自动建块、枚举/布尔规范化 | `test_python_input_creates_missing_blocks`, `test_python_input_normalizes_names_and_values` | Passed |
| INPUT-A3 | 数组与表数组 | `test_python_input_sets_table_array_entries`, `test_python_input_requires_existing_array_entries` | Passed |
| INPUT-A4 | 跨字段规则与错误 | `test_python_input_normalizes_whole_document`, `test_python_input_rejects_unknown_names` | Passed |
| INPUT-A5 | 写回与检查 | `test_python_input_write_and_validate`, `test_python_input_rejects_unknown_names`, `test_check_config_document_matches_file_check` | Passed |
| INPUT-A6 | 读取、删除与复制 | `test_python_input_get_defaults_and_missing_paths`, `test_python_input_sets_table_array_entries`, `test_python_input_copy_is_independent` | Passed |
| INPUT-A7 | 质量门 | 全量 pytest、ruff check、ruff format --check | Passed |

## 执行证据

- `tests/test_python_input.py`：`12 passed`。
- `tests/test_package.py`：`10 passed`。
- 全量：`773 passed`。
- `ruff check .`：`All checks passed!`。
- `ruff format --check .`：`182 files already formatted`。
