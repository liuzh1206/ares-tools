# T16-SCHEMA_HARDENING 测试

- 任务：`T16-SCHEMA_HARDENING`
- 当前阶段：R0（进行中）
- 设计：[T16-SCHEMA_HARDENING 设计](../architecture/T16_SCHEMA_HARDENING.md)

## 验收矩阵

| 编号 | 验收项 | 测试位置 | 状态 |
| --- | --- | --- | --- |
| SCH-A1 | 真实夹具与来源 | 夹具 README、`tests/test_inspect_cli.py`、`tests/test_bands.py`、`tests/test_dos.py` | 待复核 |
| SCH-A2 | 解析器负例 | `tests/test_artifacts.py`、`tests/test_bands.py`、`tests/test_dos.py` | 待复核 |
| SCH-A3 | 打包元数据/入口点 | 待实现 | 待实现 |
| SCH-A4 | wheel/sdist 构建与干净安装 | 构建/安装证据 | 待实现 |
| SCH-A5 | 文档与质量门 | 测试矩阵、夹具索引、lint/链接 | 待实现 |

## 审计边界

- 真实夹具：报告、eigen/bands、DOS/PDOS；记录来源和校验和。
- `optics`：T07 用户跳过，不伪造夹具、不把 `results/optics.py` 当作已实现解析器。
- 负例：缺字段、缺列、坏行、错误列数、不支持 schema、未知格式、`unavailable` 处理。
- 打包：wheel/sdist、`twine check`、临时干净安装、CLI 入口点。

## 执行证据

R0 只完成设计；R1/R2 完成后记录构建、安装、测试和审计结果。
