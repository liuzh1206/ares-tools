# T40-FRAMEWORK_REFRESH 测试记录

- 状态：已完成
- 任务：`T40-FRAMEWORK_REFRESH`
- 设计：[T40_FRAMEWORK_REFRESH](../architecture/T40_FRAMEWORK_REFRESH.md)

## 计划验收

| 编号 | 场景 | 证据 | 结果 |
| --- | --- | --- | --- |
| T40-A01 | 菜单标签和文档一致 | 菜单测试、README/USAGE/T20/T37 检查 | 通过 |
| T40-A02 | EPC 规范化 | `calcType` 默认 `phonon`、相对输出目录的 `structFile`、跨 cwd 测试 | 通过 |
| T40-A03 | `main` 拆分 | 现有 CLI 测试全部通过；`test_plot_cli` 改为 patch 新 handler 模块 | 通过 |
| T40-A04 | `menu` 拆分 | 现有菜单测试和兼容导出通过；`menu.shutil`、`_execute` 等钩子保留 | 通过 |
| T40-A05 | 功能审计 | [T40 审计记录](../implementation-notes/T40-FRAMEWORK_REFRESH_AUDIT.md) | 通过 |

后续 EPC/PAO 缺口审计补齐、菜单展开、字段补齐、Origin `.dat` 导出、EpcInput API 和功能默认值后的全量验证：`984 passed`。
