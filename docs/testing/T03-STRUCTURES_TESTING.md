# T03-STRUCTURES 测试矩阵

- 当前阶段：已完成（R2）
- 设计：[T03-STRUCTURES 设计](../architecture/T03_STRUCTURES.md)
- 状态：[T03-STRUCTURES 状态](../implementation-notes/T03-STRUCTURES_STATUS.md)

## 验收矩阵

| 验收项 | 内容 | 期望 | 证据 | 状态 |
| --- | --- | --- | --- | --- |
| T03-A1 | 有效 Direct 文件 | 标题、晶格、物种、分数坐标、运动标志解析正确 | `test_valid_direct_fixture` | Passed |
| T03-A2 | 有效 Cartesian 文件 | 缩放和 Cartesian→分数坐标转换正确 | `test_valid_cartesian_fixture_and_implicit_flags` | Passed |
| T03-A3 | 注释与空行 | 标题后空行/`#` 注释不改变字段顺序和值；标题保留 `#` 文本 | 有效夹具、`test_title_line_keeps_comment_text` | Passed |
| T03-A4 | 运动标志 | 支持 0/1、F/T、混合轴、省略全自由、Selective dynamics 行 | 有效夹具与 `test_invalid_fixtures` 的缺标志用例 | Passed |
| T03-A5 | 物种和原子数 | 标签非空唯一、原子数与标签数一致、物种下标正确 | `test_valid_direct_fixture`、`test_zero_atom_structure`、重复标签/计数错误用例 | Passed |
| T03-A6 | 缩放与晶格 | 单个正有限缩放；拒绝负/零/三数值缩放、非有限值和退化晶格 | `test_invalid_fixtures`、`test_inline_invalid_cells` | Passed |
| T03-A7 | 坐标校验 | 坐标数、数值有限性、坐标模式、行尾多余内容 | `test_invalid_fixtures`、`test_inline_invalid_cells` | Passed |
| T03-A8 | 单位 | 输入 Å 转换为内部 Bohr；Å/分数/Cartesian 派生属性一致 | `test_valid_direct_fixture`、`test_valid_cartesian_fixture_and_implicit_flags` | Passed |
| T03-A9 | 错误定位 | 格式错误带原始行号、字段和原因；退出码 3 | `test_invalid_fixtures`、`test_inline_invalid_cells` | Passed |
| T03-A10 | 只读与 I/O | 不改源文件；结构对象冻结；文件不存在/不可读为 `FileIOError`（退出码 5） | `test_structure_is_frozen`、`test_missing_file_is_an_io_error`、`test_read_structure_does_not_modify_source` | Passed |
| T03-A11 | 夹具 | valid/invalid `ares.cell` 夹具及来源说明 | `tests/fixtures/structures/`（3 个有效、10 个无效） | Passed |
| T03-A12 | 质量门 | 完整 `pytest`、`ruff check`、`ruff format --check` 通过 | 下方执行证据 | Passed |

## 执行证据

- `python -m pytest tests/test_structures.py -q`：`32 passed`。
- `python -m pytest -q`：`110 passed`。
- `ruff check .`：`All checks passed!`。
- `ruff format --check .`：`61 files already formatted`。
- `git diff --check`：通过。
- 有效夹具覆盖 Direct、Cartesian、注释/空行、混合运动标志和 Selective dynamics；无效夹具
  覆盖缩放、退化晶格、重复物种、计数不匹配、坐标模式、非法标志、缺标志、缺原子和多余内容。
