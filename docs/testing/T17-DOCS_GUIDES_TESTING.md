# T17-DOCS_GUIDES 测试

- 任务：`T17-DOCS_GUIDES`
- 当前阶段：已完成（R2）
- 设计：[T17-DOCS_GUIDES 设计](../architecture/T17_DOCS_GUIDES.md)

## 验收矩阵

| 编号 | 验收项 | 测试位置 | 状态 |
| --- | --- | --- | --- |
| DOC-A1 | 安装和 Python/依赖说明 | `USAGE.md`、`RELEASE_AND_COMPATIBILITY.md`、README | Passed |
| DOC-A2 | 命令示例和输入/输出示例 | `USAGE.md`；与 CLI 实际帮助核对 | Passed |
| DOC-A3 | 发布/兼容说明 | `RELEASE_AND_COMPATIBILITY.md`、设计/架构交叉检查 | Passed |
| DOC-A4 | 索引与链接 | `docs/README.md`、根 README、链接检查 | Passed |
| DOC-A5 | 质量门 | 全量测试/ruff/链接 | Passed |

## 审查计划

- 对照 `arestools --help` 和实际命令核对示例参数，不复制不存在的选项；
- 核对跳过范围（光学、Wannier）和 PAO T23/T24 支持说明、当前版本说明；
- 运行链接检查；
- 不运行 ARES，不发布。

## 执行证据

- 文档入口：`docs/guides/USAGE.md`、`docs/guides/RELEASE_AND_COMPATIBILITY.md`、根 README
  和 `docs/README.md`。
- 核对范围：Python 3.11/12/13、基础依赖、所有已实现命令、k 点六种模式、ASE 自动路径、
  配置备份/原子写、光学跳过和 `0.1.0` 版本。
- 未运行 ARES，未发布；全量测试与 lint 在 R2 复核。
- R2 复核：全量测试 `631 passed`；`ruff check .` 通过；`ruff format --check .` 为
  `144 files already formatted`；文档链接无断链。
