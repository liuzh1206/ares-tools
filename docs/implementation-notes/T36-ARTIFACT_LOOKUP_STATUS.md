# T36-ARTIFACT_LOOKUP 实现状态

- 状态：已完成（R1）
- 任务：`T36-ARTIFACT_LOOKUP`
- 设计：[T36_ARTIFACT_LOOKUP](../architecture/T36_ARTIFACT_LOOKUP.md)

## 实现

- `ares/artifacts.py` 新增 `DataSource` 和 `resolve_data_source`，实现输入配置
  outdir/prefix 优先、outdir 唯一 prefix 搜索、多 prefix 歧义报错和显式文件兜底。
- 报告存在时继续优先使用报告 `artifacts`；报告缺失时按规范文件名定位
  `<prefix>.bands.dat`、`<prefix>.eigen.dat`、`<prefix>.dos.dat`、`<prefix>.pdos.dat`。
- `bands extract`、`bands plot`、`dos extract`、`dos plot` 全部改用共享 resolver；
  `bands plot` 和 `dos plot` 新增 `--file FILE`。
- Bands/DOS 的菜单表单同步暴露 Config、Prefix、Outdir、File；提取菜单增加 `dat` 格式、
  宽表和相对 Fermi 开关，DOS plot 增加 File 字段。
- 菜单在 Config/Directory 改变后自动填入可识别的 prefix；目录有多个 prefix 且未手动
  指定时，Prefix 字段和摘要显示错误色。
- `inspect` 保持报告中心，不扫描目录。
- 定位失败、schema 错误和多 prefix 歧义继续映射到既有错误类别；`--file` 仍按产物
  kind/schema 校验。
- 现有 `.dat` 默认命名和自旋拆文件逻辑在本次代码中一并接入同一个解析结果，使用
  `source.prefix` 作为默认文件名前缀。

## 验证

- 相关测试：能带/DOS 提取、绘图、产物解析和导出模块全部通过。
- 全量测试：867 passed。
- `ruff check .`：通过。
- `ruff format --check .`：通过。
