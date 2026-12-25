# T26-PYTHON_INPUT_API 测试

- 设计：[T26-PYTHON_INPUT_API](../architecture/T26_PYTHON_INPUT_API.md)
- 状态：进行中（R0）

## 测试矩阵

| 编号 | 内容 | 测试 | 状态 |
| --- | --- | --- | --- |
| INPUT-A1 | 模板构造与对象转换 | `test_python_input_from_init`, `test_python_input_from_derived`, `test_python_input_from_pao_properties` | Planned |
| INPUT-A2 | 路径、自动建块、枚举/布尔规范化 | `test_python_input_creates_missing_blocks`, `test_python_input_normalizes_names_and_values` | Planned |
| INPUT-A3 | 数组与表数组 | `test_python_input_sets_table_array_entries`, `test_python_input_appends_entries` | Planned |
| INPUT-A4 | 跨字段规则与错误 | `test_python_input_normalizes_whole_document`, `test_python_input_rejects_unknown_names`, `test_python_input_requires_append_for_missing_array` | Planned |
| INPUT-A5 | 写回与检查 | `test_python_input_write_and_render`, `test_python_input_write_validates`, `test_python_input_validation_reports_unknown_fields` | Planned |
| INPUT-A6 | 质量门 | 全量 pytest、ruff check、ruff format --check | Planned |

## 执行证据

- 待 R1。
