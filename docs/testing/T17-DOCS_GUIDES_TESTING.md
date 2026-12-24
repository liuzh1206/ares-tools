# T17-DOCS_GUIDES 测试

- 任务：`T17-DOCS_GUIDES`
- 当前阶段：R0（进行中）
- 设计：[T17-DOCS_GUIDES 设计](../architecture/T17_DOCS_GUIDES.md)

## 验收矩阵

| 编号 | 验收项 | 测试位置 | 状态 |
| --- | --- | --- | --- |
| DOC-A1 | 安装和 Python/依赖说明 | 设计、README、使用指南 | 待实现 |
| DOC-A2 | 命令示例和输入/输出示例 | 使用指南；与 CLI 实际帮助核对 | 待实现 |
| DOC-A3 | 发布/兼容说明 | 兼容文档、设计/架构交叉检查 | 待实现 |
| DOC-A4 | 索引与链接 | `docs/README.md`、根 README、链接检查 | 待实现 |
| DOC-A5 | 质量门 | 全量测试/ruff/链接 | 待实现 |

## 审查计划

- 对照 `arestools --help` 和实际命令核对示例参数，不复制不存在的选项；
- 核对跳过范围（光学、Wannier/PAO）和当前版本说明；
- 运行链接检查；
- 不运行 ARES，不发布。

## 执行证据

R0 只完成设计；R1/R2 完成后记录文档核对和链接结果。
