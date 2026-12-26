# T29-TOML_RENDERING 测试

| ID | 行为 | 测试 | 结果 |
| --- | --- | --- | --- |
| TOML-A1 | 双层数组多行、标量数组单行 | `test_cli_line_path_renders_multiline`、`test_cli_reduced_to_stdout`、`test_cli_explicit_from_file` | 通过 |
| TOML-A2 | k 点片段仍可解析 | 现有 `tests/test_kpoints_cli.py` | 通过 |
| TOML-A3 | optics 派生字段有注释 | `test_nscf_optics_output_has_comments` | 通过 |
| TOML-A4 | 派生基础字段有注释 | 同上 | 通过 |
| TOML-A5 | `config init` 注释和数组格式保持 | `test_init_comments_describe_defaults_and_align`、`test_init_comments_cover_optional_fields` | 通过 |
| TOML-A6 | 共享渲染器用于配置和 k 点 | 目标测试与全量测试 | 通过 |
| TOML-A7 | Python API 注释默认开启且可关闭 | `test_python_input_render_and_write_can_omit_comments`、`test_epc_input_render_and_write_can_omit_comments`、`test_init_comments_can_be_omitted`、`test_derived_output_can_omit_comments`、`test_pao_properties_can_omit_comments` | 通过 |

## 证据

- 全量测试：801 passed。
- `ruff check .` / `ruff format --check .`：通过；195 files already formatted。
