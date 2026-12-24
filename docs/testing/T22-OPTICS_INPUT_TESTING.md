# T22-OPTICS_INPUT 测试矩阵

- 状态：R0
- 设计：[T22-OPTICS_INPUT 设计](../architecture/T22_OPTICS_INPUT.md)

| 验收项 | 内容 | 证据 | 状态 |
| --- | --- | --- | --- |
| OPTI-A1 | 词表与单位 | `OMEGAMAX`/`NEDOS`/`CSHIFT` 对应 `omega_max`/`npoints`/`broadening`；旧 eV 字段拒绝 | 待实现 |
| OPTI-A2 | 直接参数 | 三个直接参数生成正确 `[OPT]`，合并源段，范围正确 | 待实现 |
| OPTI-A3 | fragment 兼容 | `--optics-file` 仍整体替换 `[OPT]`；直接参数与 fragment 互斥 | 待实现 |
| OPTI-A4 | 任务边界 | 非 optics 任务拒绝光学直接参数；固定势来源约束不变 | 待实现 |
| OPTI-A5 | 菜单 | target=optics 时提供直接参数/fragment；打印等价 argv | 待实现 |
| OPTI-A6 | 配置检查 | `omega_max > 0`、`npoints >= 2`、`broadening > 0` | 待实现 |
| OPTI-A7 | 质量门 | 全量 pytest、ruff check、ruff format --check | 待实现 |
