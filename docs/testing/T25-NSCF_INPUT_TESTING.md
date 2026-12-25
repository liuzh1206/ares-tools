# T25-NSCF_INPUT 测试矩阵

- 设计：[T25-NSCF_INPUT](../architecture/T25_NSCF_INPUT.md)
- 状态：R0

| 验收 | 内容 | 证据 | 状态 |
| --- | --- | --- | --- |
| NSCF-A1 | 独立 CLI | `test_cli_nscf_generates_from_scf`、`test_cli_nscf_requires_kpoints` | Pending |
| NSCF-A2 | NSCF 契约 | SCF 来源、line/explicit k 点、`NBND`、`[OUT]` 不继承、`POTSRC` | Pending |
| NSCF-A3 | PAO 附加 | `--attach-pao` 与直接 PAO 选项生成 `[PAO]` | Pending |
| NSCF-A4 | 菜单入口 | 顶层第 1/2 项名称和顺序；NSCF 表单成功、失败保留设置、等价 argv | Pending |
| NSCF-A5 | 兼容 | 原有 `config derive --task nscf` 测试继续通过 | Pending |
| NSCF-A6 | 质量门 | 全量 pytest、ruff check、ruff format --check | Pending |

## 执行证据

R0 尚未运行代码测试；R1 完成后记录。
