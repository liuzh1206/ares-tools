# T15-CI_MATRIX 状态

- 任务：`T15-CI_MATRIX`
- 分支：`main`（按用户要求直接在主分支完成）
- 基线：`d659f02`
- 当前阶段：已完成（R2）
- 第一个未完成阶段：无
- 设计：[T15-CI_MATRIX 设计](../architecture/T15_CI_MATRIX.md)
- 测试矩阵：[T15-CI_MATRIX 测试](../testing/T15-CI_MATRIX_TESTING.md)
- 开放问题：[T15-CI_MATRIX 开放问题](../open-questions/T15-CI_MATRIX_OPEN_QUESTIONS.md)

## 阶段表

| 阶段 | 内容 | 前置 | 退出条件 | 状态 |
| --- | --- | --- | --- | --- |
| R0 | OQ-07 决策、CI/矩阵设计和测试计划 | `main` 基线 | 设计冻结 | 已完成 |
| R1 | 版本元数据、CI 工作流、本地矩阵验证和文档同步 | R0 | 三版本矩阵通过，OQ-07 关闭 | 已完成 |
| R2 | 契约文档同步、完整检查、验收记录 | R1 | 全部验收行有证据，工作树干净 | 已完成 |

## 依赖

- M1–M3 功能已完成。
- `TASKS.md` 的 M4 任务顺序：T15 → T16 → T17 → T18 → T19。
- GitHub 仓库远端已配置；本任务只创建工作流，不 push。

## 当前范围与缺口

- OQ-07 已关闭；2026-12-26 更新为 `requires-python = ">=3.10"`、Ruff `py310` 和
  CI 矩阵 3.10–3.15。
- 初始本地矩阵 3.11/3.12/3.13 测试通过；远端 GitHub Actions 尚未执行（未 push）。

## 实现结果（R1）

- `pyproject.toml` 更新 Python 最低版本为 3.11、Ruff 目标为 `py311`；修复 `zip()` 的
  Python 3.10+ 严格参数检查。
- 新增 `.github/workflows/ci.yml`，在 `ubuntu-latest` 上验证 3.11/3.12/3.13，安装
  `.[dev]` 后运行 `pytest`、`ruff check .` 和 `ruff format --check .`。
- 本地矩阵（uv 安装的隔离解释器）：
  - Python 3.11.18：`629 passed`；
  - Python 3.12.16：`629 passed`；
  - Python 3.13.0：`629 passed`；
- 当前环境 `ruff check .` 通过，`ruff format --check .` 为 `134 files already formatted`。
- OQ-07 关闭；`DEVELOPMENT.md`、项目规范、总体设计和文档索引已同步。
- R0 提交：`37f1796 docs(ci): record T15 Python matrix and CI design`。
- R1 提交：`334bfef ci: verify Python 3.11-3.13 matrix`。

## 下一步

任务已关闭；下一任务为 `T16-SCHEMA_HARDENING`。
