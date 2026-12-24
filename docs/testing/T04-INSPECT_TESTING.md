# T04-INSPECT 测试矩阵

- 当前阶段：R2
- 设计：[T04-INSPECT 设计](../architecture/T04_INSPECT.md)
- 状态：[T04-INSPECT 状态](../implementation-notes/T04-INSPECT_STATUS.md)

## 验收矩阵

| 验收项 | 内容 | 期望 | 证据 | 状态 |
| --- | --- | --- | --- | --- |
| T04-A1 | 运行上下文 | 默认配置、`--dir`、`--config`、`--prefix`、`--outdir` 解析正确；outdir 相对配置目录 | `test_inspect_defaults_to_current_directory`、`test_prefix_and_outdir_from_config`、`test_prefix_and_outdir_overrides_take_precedence`、`test_explicit_config_uses_cwd_and_config_directory_for_outdir` | Passed |
| T04-A2 | 配置读取 | 输入配置接受大写/规范小写名称；无效 TOML/词表错误为退出码 3，I/O 错误为 5 | `tests/test_config.py` 7 项 | Passed |
| T04-A3 | 报告解析 | schema 1；必需字段、status、converged 类型校验；区分 status 与 converged | `test_running_report_converged_and_counts_are_null`、缺字段/类型用例 | Passed |
| T04-A4 | 产物发现 | 只使用报告 artifacts；相对路径基准正确；kind 映射正确；检查 exists；不扫描目录 | `test_inspect_real_fixture`、`test_artifact_kind_mapping`、`test_inspect_does_not_scan_directory_for_unlisted_artifacts` | Passed |
| T04-A5 | 真实夹具 | 真实 ARES 小算例上定位报告和 `.eigen.dat`，并正确显示缺失的声明产物 | `test_inspect_real_fixture`；夹具见下节 | Passed |
| T04-A6 | `.log` 独立性 | 存在误导性 `.log` 时，inspect 的 calculation/status/converged/产物仍来自配置与报告 | `test_inspect_uses_report_not_log_for_scientific_fields` | Passed |
| T04-A7 | 输出 | 文本摘要与稳定 `--json` schema 1；字段类型、顺序和绝对路径正确 | `test_inspect_payload_is_schema_1_with_absolute_paths`、`test_inspect_text_output`、`test_inspect_json_output` | Passed |
| T04-A8 | 错误退出码 | 缺报告/schema 不支持/字段不全为 4；配置内容错误为 3；I/O 错误为 5；参数错误为 2 | `test_missing_report_is_an_artifact_error`、`test_unsupported_report_schema_is_an_artifact_error`、CLI 错误用例 | Passed |
| T04-A9 | CLI 边界 | 非 TTY 不等待输入；`--json` stdout 纯净；诊断写 stderr | `test_inspect_subprocess_non_tty_does_not_wait`、`test_inspect_json_output`、缺报告 stdout 断言 | Passed |
| T04-A10 | 质量门 | 完整 `pytest`、`ruff check`、`ruff format --check` 通过 | 下方执行证据 | Passed |

## 夹具计划

- 目标目录：`tests/fixtures/ares_runs/scf_si_gamma/`。
- 真实 ARES 小算例：2 原子 Si、Gamma、LDA、8 带、SCF 收敛、开启 stress。
- 保留 `ares.toml`、`ares.json`、`ares.eigen.dat`、`ares.steps`。
- 不提交 `.log`、WFC 清单、二进制密度/波函数或其他大文件；报告的 `artifacts` 仍声明这些
  路径，以验证缺失产物显示。
- 夹具报告中的机器相关绝对路径改为相对路径；数值、结构、状态和产物列表顺序保持不变。
- 输入/输出文件来源、提取命令和校验和在 R1 完成后写入本节和夹具说明。

### 夹具实际记录

- 生成命令：`ares ares.toml`（使用夹具中的 `ares.toml`）。
- 输入：2 原子 Si、Gamma、LDA、8 带、SCF 收敛、开启 stress；输入配置使用数值枚举，
  便于本项目词表读取。
- 保留文件及校验和：

```text
ares.toml        fe5a12eddf9dd0fc3a35b27b3196344bc82cc46edea146816075e586b85477d6
ares.json        54c0a0132f15770b86e3ba01f9ef69e01d7d180fc6b59cd7f5d2d2f590c0fcee
ares.eigen.dat   f5c6f88619d2d33721d5a264d42193103ba04c2c761736dd015ba43602489f46
ares.steps       dc7e8193b5703a95f06eb3db788b3f6cd9be6e7b631c6b9359b2ed1951550f42
```

- 报告中的机器相关绝对路径已改为相对路径；只改变了
  `.system.species[0].pseudo.file` 和 `.artifacts[*]` 路径字符串，未改变数值、结构、状态和
  产物顺序。
- 未提交 `ares.log`、`ares.wfc/manifest.json`、二进制密度/波函数、结构和赝势输入；报告的
  `artifacts` 仍声明这些路径，`inspect` 对它们显示 `exists: false`。

## 执行证据

- 目标测试：`.venv/bin/python -m pytest tests/test_config.py tests/test_artifacts.py tests/test_inspect_cli.py -q`：
  `41 passed`。
- 全量测试：`.venv/bin/python -m pytest -q`：`151 passed`。
- `ruff check .`：`All checks passed!`。
- `ruff format --check .`：`69 files already formatted`。
- CLI smoke：`python -m ares_tools inspect --dir tests/fixtures/ares_runs/scf_si_gamma` 与
  `--json` 输出均可解析；`--version` 输出报告 schema 1。
