# T15-CI_MATRIX 设计

- 状态：已完成（R2；2026-12-26 更新支持范围）
- 任务：`T15-CI_MATRIX`
- 依据：[任务拆分](TASKS.md)、[开发流程](../AI_END_TO_END_WORKFLOW.md)、
  [开发约定](../../DEVELOPMENT.md)
- 范围：OQ-07 的 Python 版本决定、GitHub Actions 测试工作流和基础依赖安装验证
- 非目标：发布到 PyPI、构建产物审计（T18）、跨操作系统矩阵、可选依赖 extra

## 1. OQ-07 决定

- 最低 Python 版本为 **3.10**。
- 支持并验证的 CI 矩阵为 `3.10`–`3.15`，运行在 `ubuntu-latest`。
- 理由：
  - 按用户要求保留 Python 3.10 兼容；Python 3.9 不支持，源码和测试需要 Python 3.10 的
    `zip(strict=True)` 与 `entry_points(group=...)`；
  - Python 3.10 已过生命周期支持窗口；最新 ASE 要求 Python 3.11，pip 会在 3.10 上选择
    仍支持该版本的依赖；
  - 项目是纯 Python 包，没有必须在旧版 Python 上运行的代码；
  - 跨 OS 矩阵留到后续独立任务。
- `pyproject.toml` 更新 `requires-python = ">=3.10"`，Ruff `target-version = "py310"`；
  `DEVELOPMENT.md`、项目规范和 OQ-07 同步。

## 2. GitHub Actions

新增 `.github/workflows/ci.yml`：

- 触发：`push`、`pull_request`；
- 权限：只读 `contents`；
- `ubuntu-latest`，矩阵 `python-version: ["3.10", "3.11", "3.12", "3.13", "3.14", "3.15"]`；
- 步骤：
  1. `actions/checkout`；
  2. `actions/setup-python`；
  3. 升级 pip 并 `python -m pip install -e ".[dev]"`；
  4. `python -m pytest`；
  5. `ruff check .`；
  6. `ruff format --check .`；
- 不使用 `plot`/`kpath` extra；ASE 与 matplotlib 是基础依赖；
- 不在 CI 中运行 ARES、下载科学数据或发布包。

## 3. 本地矩阵证据

R1 最初使用 uv 安装/隔离 Python 3.11 和 3.12，与项目 3.13 环境分别运行同一测试和 lint
命令。2026-12-26 支持范围更新后，CI 矩阵扩展到 3.10–3.15。

## 4. 验收

- OQ-07 关闭，`pyproject.toml`、`DEVELOPMENT.md`、项目规范和 OQ 文档一致；
- CI 工作流语法可读、矩阵包含三个版本；
- 三个 Python 版本本地矩阵测试通过；
- 基础安装（含 ASE/matplotlib）直接运行完整测试；
- 无任何发布/push 动作。
