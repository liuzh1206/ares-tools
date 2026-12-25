# T29-TOML_RENDERING 测试

| ID | 行为 | 测试 | 结果 |
| --- | --- | --- | --- |
| TOML-A1 | 双层数组多行、标量数组单行 | `test_kpoints_line_renders_path_multiline` | 待执行 |
| TOML-A2 | k 点片段仍可解析 | 现有 `tests/test_kpoints_cli.py` | 待执行 |
| TOML-A3 | optics 派生字段有注释 | `test_nscf_optics_output_has_comments` | 待执行 |
| TOML-A4 | 派生基础字段有注释 | 同上 | 待执行 |
| TOML-A5 | `config init` 注释和数组格式保持 | `test_init_comments_describe_defaults_and_align`、`test_init_comments_cover_optional_fields` | 待执行 |
| TOML-A6 | 共享渲染器用于配置和 k 点 | 目标测试与全量测试 | 待执行 |
