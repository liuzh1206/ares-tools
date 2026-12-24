# T15-CI_MATRIX 测试

- 任务：`T15-CI_MATRIX`
- 当前阶段：R0（进行中）
- 设计：[T15-CI_MATRIX 设计](../architecture/T15_CI_MATRIX.md)

## 验收矩阵

| 编号 | 验收项 | 测试位置 | 状态 |
| --- | --- | --- | --- |
| CI-A1 | OQ-07 版本决定 | 设计、`pyproject.toml`、`DEVELOPMENT.md` | 待实现 |
| CI-A2 | GitHub Actions 工作流 | `.github/workflows/ci.yml` 静态检查 | 待实现 |
| CI-A3 | 3.11/3.12/3.13 本地矩阵 | 三个 venv 的 `pytest`/lint 证据 | 待实现 |
| CI-A4 | 基础安装测试 | 各 venv 的 `pip install -e ".[dev]"` | 待实现 |
| CI-A5 | 质量门 | 全量测试、ruff 和文档索引 | 待实现 |

## 矩阵计划

- Python：3.11、3.12、3.13。
- 平台：本地 Linux 验证；CI 配置为 `ubuntu-latest`。
- 命令：`python -m pytest`、`ruff check .`、`ruff format --check .`。
- 依赖：基础安装 `.[dev]`，不安装 `plot`/`kpath` extra。

## 执行证据

R0 只完成设计；R1/R2 完成后记录解释器版本、测试和 lint 结果。
