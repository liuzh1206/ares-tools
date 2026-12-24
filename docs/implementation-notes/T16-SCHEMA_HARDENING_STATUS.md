# T16-SCHEMA_HARDENING 状态

- 任务：`T16-SCHEMA_HARDENING`
- 分支：`main`（按用户要求直接在主分支完成）
- 基线：`968fa25`
- 当前阶段：已完成（R2）
- 第一个未完成阶段：无
- 设计：[T16-SCHEMA_HARDENING 设计](../architecture/T16_SCHEMA_HARDENING.md)
- 测试矩阵：[T16-SCHEMA_HARDENING 测试](../testing/T16-SCHEMA_HARDENING_TESTING.md)
- 开放问题：[T16-SCHEMA_HARDENING 开放问题](../open-questions/T16-SCHEMA_HARDENING_OPEN_QUESTIONS.md)

## 阶段表

| 阶段 | 内容 | 前置 | 退出条件 | 状态 |
| --- | --- | --- | --- | --- |
| R0 | 夹具/负例审计范围、打包计划和测试计划 | `main` 基线 | 设计冻结 | 已完成 |
| R1 | 元数据/打包测试、开发依赖和验证证据 | R0 | 构建安装通过，审计记录完整 | 已完成 |
| R2 | 文档同步、完整检查、验收记录 | R1 | 全部验收行有证据，工作树干净 | 已完成 |

## 依赖

- `T04-INSPECT`、`T05-EXTRACT_BANDS`、`T06-EXTRACT_DOS`：真实夹具和解析器。
- `T07-EXTRACT_OPTICS`：用户跳过，optical 解析器和夹具不作为本任务依赖。
- `T15-CI_MATRIX`：Python 3.11/3.12/3.13 矩阵与基础安装。

## 当前范围与缺口

- 夹具/解析器正例与负例已复核并形成矩阵；真实夹具来源记录保留。
- `build`/`twine` 已加入开发依赖；wheel/sdist 构建、`twine check` 和干净安装通过。
- optics 解析器未实现（按用户要求跳过）；没有伪造 optics 夹具或正例。

## 实现结果（R1）

- 新增 `test_requires_python_contract` 和 `test_console_script_entry_point`，运行时依赖测试
  继续覆盖 ASE/matplotlib 基础依赖和移除 extra。
- `pyproject.toml` 的开发依赖增加 `build`、`twine`；`DEVELOPMENT.md` 同步。
- 构建 `dist/ares_tools-0.1.0.tar.gz` 和 wheel，`twine check` 均 PASSED。
- 在临时干净 Python 3.13 虚拟环境中分别安装 wheel 和 sdist，导入版本 `0.1.0`，
  `arestools --version` 输出正常。
- T16 目标测试：`tests/test_package.py` 为 `7 passed`；全量：`631 passed`；
  `ruff check .` 通过；`ruff format --check .` 为 `138 files already formatted`。
- 夹具审计确认 reports/eigen/bands/DOS/PDOS 正负例；`tests/fixtures/README.md` 明确
  optics 没有夹具/解析器。
- R0 提交：`04b937f docs(schema): record T16 hardening audit design`。
- R1 提交：`e4cb631 test(packaging): harden schema and distribution checks`。

## 下一步

任务已关闭；下一任务为 `T17-DOCS_GUIDES`。
