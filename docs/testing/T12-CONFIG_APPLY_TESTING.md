# T12-CONFIG_APPLY 测试

- 任务：`T12-CONFIG_APPLY`
- 当前阶段：已完成（R2）
- 设计：[T12-CONFIG_APPLY 设计](../architecture/T12_CONFIG_APPLY.md)

## 验收矩阵

| 编号 | 验收项 | 测试位置 | 状态 |
| --- | --- | --- | --- |
| CFA-A1 | 片段读取/转换 | `test_fragment_rejects_non_simple_structures`、`test_unknown_fragment_fields_are_preserved_and_warned` | Passed |
| CFA-A2 | section 身份/合并 | `test_append_new_section_preserves_existing_text`、`test_existing_section_requires_replace`、`test_replace_section_identity_and_preserve_comments`、`test_replace_only_simple_section_preserves_nested_table` | Passed |
| CFA-A3 | 文本保真 | `test_replace_section_identity_and_preserve_comments`、`test_append_after_missing_final_newline`、`test_multiline_array_does_not_confuse_section_boundaries`、`test_multiline_string_does_not_confuse_section_boundaries`、`test_apply_can_use_crlf_and_preserve_untouched_bytes` | Passed |
| CFA-A4 | 安全写入 | `test_dry_run_does_not_write_or_backup`、`test_second_identical_apply_is_noop`、`test_existing_backup_is_not_overwritten`、`test_backup_file_*` | Passed |
| CFA-A5 | CLI/错误 | `tests/test_config_apply_cli.py` 全部用例、`test_merged_invalid_toml_is_rejected_without_writing`、`test_missing_inputs_are_io_errors` | Passed |
| CFA-A6 | 质量门 | 下方执行证据 | Passed |

## 夹具计划

- 使用 T04 SCF 输入夹具和临时目标文件，构造注释、未知 section、嵌套 table、数组 table、
  重复大小写 section、已有备份和末尾换行场景。
- 片段来源使用临时 TOML；不调用 ARES，不读取结构或赝势。
- 测试同时断言目标未修改、备份字节与原文一致、未触及文本逐字保留。

## 执行证据

- 目标测试：`.venv/bin/python -m pytest tests/test_config_apply.py tests/test_config_apply_cli.py tests/test_fs.py -q`：
  `41 passed`。
- 全量测试：`.venv/bin/python -m pytest -q`：`569 passed`。
- `ruff check .`：`All checks passed!`。
- `ruff format --check .`：`119 files already formatted`。
- 文本保持：测试覆盖注释、未知 section、嵌套/数组 table、多行数组、多行字符串、CRLF、
  末尾换行和已有 `.bak` 编号备份。
- 没有调用 ARES，也没有引入全局默认配置。
