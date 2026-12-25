# T36-ARTIFACT_LOOKUP 设计

- 状态：进行中（R1）
- 任务：`T36-ARTIFACT_LOOKUP`
- 依据：[总体设计](ARES_TOOLS_DESIGN.md)第 7.1.1 节、第 7.3/7.4 节，
  [软件架构](SOFTWARE_ARCHITECTURE.md)第 7 节，[设计待确认项](../open-questions/DESIGN_OPEN_QUESTIONS.md)
  OQ-08
- 范围：`src/ares_tools/ares/artifacts.py` 的数据产物定位、所有现有结果后处理/绘图
  命令（`bands`/`dos` 的 extract/plot）、对应测试和文档
- 非目标：`inspect` 改为扫描模式；解析 `.log`；改变 `.dat` 输出格式；本次不新增投影
  能带或光学后处理命令；后续新增的后处理/绘图命令必须复用同一 resolver

## 1. 目标

数据后处理和绘图按统一优先级定位输入产物：

1. 输入配置（显式 `--config` 或默认 `<dir>/ares.toml`）提供 outdir/prefix 时，优先按
   该 outdir/prefix 定位。报告存在时优先使用报告声明的同类产物；报告缺失或未声明该产物
   时，按规范文件名查找唯一匹配。
2. 手动指定 `--prefix`/`--outdir` 时按显式值覆盖。只给 outdir 而没有可用 prefix 时，
   在 outdir 中按所需产物后缀搜索；匹配到多个不同 prefix 时列出候选并报错，要求用
   `--prefix` 重新指定。配置或 `--prefix` 已给出 prefix 时按该 prefix 定位，不报歧义。
3. `--file` 作为最后的显式兜底；只有自动定位失败或用户明确覆盖时使用，仍按 kind、
   schema 和格式校验。

## 2. 接口

`ares.artifacts.resolve_data_source(directory, *, config, prefix, outdir, file, kinds)`
返回 `DataSource`：

- `directory`/`config`/`prefix`/`outdir`：定位上下文；
- `report`：报告存在时的绝对路径，否则为 `None`；
- `fermi_energy_ha`：报告标量 Fermi；报告缺失时为 `None`，保留数据文件的回退；
- `artifact`：选中的绝对数据路径。

候选 kind 的顺序由命令指定：能带为 `bands`、`eigen`；DOS/PDOS 由 `--kind` 决定。
报告 artifacts 与规范文件名冲突时优先报告声明；报告缺失时使用
`<prefix>.bands.dat`、`<prefix>.eigen.dat`、`<prefix>.dos.dat`、`<prefix>.pdos.dat`。

## 3. CLI 接入

- `bands extract`/`bands plot` 使用 `bands` 和 `eigen` 候选；
- `dos extract`/`dos plot` 使用 `total`/`pdos` 对应的候选；
- `bands plot` 和 `dos plot` 新增 `--file FILE`；
- `bands`/`dos` 的 extract/plot 菜单表单同步提供 Config、Prefix、Outdir 和 File；提取
  表单还提供 `dat` 格式、宽表和相对 Fermi 选项；
- 菜单在 Config 或 Directory 改变后自动识别唯一 prefix；只有目录匹配到多个 prefix 且
  未手动指定时，Prefix 字段和摘要显示错误色；
- 所有现有结果后处理和绘图命令共用 `resolve_data_source`，不各自实现新的搜索逻辑；
- `inspect` 继续要求并只读取报告，不改变既有行为；
- 找不到产物、报告/数据 schema 错误或 outdir 多 prefix 歧义时使用既有退出码和错误类别。

## 4. 验收

- 报告缺失时，能按输入配置的 outdir/prefix 找到规范文件；
- 只有 outdir 且唯一 prefix 时可定位；
- 同一种产物在 outdir 中有多个 prefix 时退出码 4 并列出候选；
- 图像命令与提取命令行为一致，且支持显式 `--file`；
- 现有报告 artifacts 优先、筛选、格式和绘图测试保持通过。
