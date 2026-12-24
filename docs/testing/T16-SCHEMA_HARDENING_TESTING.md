# T16-SCHEMA_HARDENING 测试

- 任务：`T16-SCHEMA_HARDENING`
- 当前阶段：R1（实现完成，待 R2）
- 设计：[T16-SCHEMA_HARDENING 设计](../architecture/T16_SCHEMA_HARDENING.md)

## 验收矩阵

| 编号 | 验收项 | 测试位置 | 状态 |
| --- | --- | --- | --- |
| SCH-A1 | 真实夹具与来源 | 夹具 README、`tests/test_inspect_cli.py`、`tests/test_bands.py`、`tests/test_dos.py`；optics 明确跳过 | Passed |
| SCH-A2 | 解析器负例 | `tests/test_artifacts.py`、`tests/test_bands.py`、`tests/test_dos.py` | Passed |
| SCH-A3 | 打包元数据/入口点 | `test_runtime_dependencies_include_ase_and_matplotlib`、`test_requires_python_contract`、`test_console_script_entry_point` | Passed |
| SCH-A4 | wheel/sdist 构建与干净安装 | `python -m build`、`twine check`、两个临时 venv 安装 | Passed |
| SCH-A5 | 文档与质量门 | 测试矩阵、夹具索引、全量测试和 lint | Passed |

## 审计边界

- 真实夹具：报告、eigen/bands、DOS/PDOS；记录来源和校验和。
- `optics`：T07 用户跳过，不伪造夹具、不把 `results/optics.py` 当作已实现解析器。
- 负例：缺字段、缺列、坏行、错误列数、不支持 schema、未知格式、`unavailable` 处理。
- 打包：wheel/sdist、`twine check`、临时干净安装、CLI 入口点。

## 执行证据

- `tests/test_package.py`：`7 passed`；全量：`631 passed`。
- 构建：`python -m build --no-isolation` 生成 sdist 和 wheel；两个 `twine check` 均 PASSED。
- 干净安装：Python 3.13 临时 venv 分别安装 wheel 和 sdist，导入版本 `0.1.0`，
  `arestools --version` 输出 `arestools 0.1.0 (ARES report schema 1)`。
- `ruff check .` 通过；`ruff format --check .` 为 `138 files already formatted`。
- 夹具审计：已有真实 reports/eigen/bands/DOS/PDOS 来源；`T07-EXTRACT_OPTICS` 跳过，
  `results/optics.py` 不作为已实现解析器，不伪造 optics 数据。
