# T15-CI_MATRIX 测试

- 任务：`T15-CI_MATRIX`
- 当前阶段：已完成（R2）
- 设计：[T15-CI_MATRIX 设计](../architecture/T15_CI_MATRIX.md)

> 2026-12-26：OQ-07 更新为 Python >=3.10，CI 矩阵扩展为 3.10–3.15。下方 629 passed
> 记录是 2026-12-24 当时 3.11–3.13 的任务证据。

## 验收矩阵

| 编号 | 验收项 | 测试位置 | 状态 |
| --- | --- | --- | --- |
| CI-A1 | OQ-07 版本决定 | 设计、`pyproject.toml`、`DEVELOPMENT.md`、OQ-07 | Passed |
| CI-A2 | GitHub Actions 工作流 | `.github/workflows/ci.yml` 静态 YAML 检查 | Passed |
| CI-A3 | 3.11/3.12/3.13 本地矩阵 | 三个隔离解释器的 `629 passed` | Passed |
| CI-A4 | 基础安装测试 | 各 venv 的 `pip install -e ".[dev]"` 成功 | Passed |
| CI-A5 | 质量门 | 全量测试、ruff、格式和链接检查 | Passed |

## 矩阵计划

- Python：3.11、3.12、3.13。
- 平台：本地 Linux 验证；CI 配置为 `ubuntu-latest`。
- 命令：`python -m pytest`、`ruff check .`、`ruff format --check .`。
- 依赖：基础安装 `.[dev]`，不安装 `plot`/`kpath` extra。

## 执行证据

- 本地矩阵（uv 安装的隔离解释器）：
  - Python 3.11.18：`629 passed`；
  - Python 3.12.16：`629 passed`；
  - Python 3.13.0：`629 passed`；
- 当前环境：`ruff check .` 通过；`ruff format --check .` 为 `134 files already formatted`。
- CI 工作流静态 YAML 解析通过，矩阵为 3.11/3.12/3.13；远端 GitHub Actions 未运行，未 push。
- 基础安装命令均为 `python -m pip install -e ".[dev]"`；ASE 和 matplotlib 是基础依赖。
