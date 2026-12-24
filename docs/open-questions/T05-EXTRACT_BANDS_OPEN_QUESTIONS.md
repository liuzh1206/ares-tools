# T05-EXTRACT_BANDS 开放问题

- 任务：`T05-EXTRACT_BANDS`
- 设计：[T05-EXTRACT_BANDS 设计](../architecture/T05_EXTRACT_BANDS.md)
- 当前阶段：已完成（R2）
- 阻塞项：无；以下问题在 R0 已决定。

## OQ-1 筛选 CLI

- 问题：设计只列出 `--spin`，没有冻结带范围和能量窗口的具体参数。
- 备选：额外使用 `--bands`/`--emin`/`--emax`，或使用成对范围参数。
- 决定：`--band-range MIN MAX`（1-based 闭区间）；`--energy-window MIN MAX` 与必需的
  `--energy-unit ha|ev`。筛选后无行时报错。
- 影响：CLI、`filter` API、测试和设计 4.2/7.3。

## OQ-2 默认输出与覆盖

- 问题：提取命令的默认格式、stdout/文件行为和覆盖策略未在子命令行中明确。
- 决定：默认 `csv` 写 stdout；`-o`/`--output FILE` 写文件；已有普通输出文件需 `--force`；
  原子替换；即使 `--force` 也不覆盖当前选中的输入产物。
- 影响：CLI、`core/fs`、测试和导出契约。

## OQ-3 默认产物优先级和显式文件

- 问题：报告声明多个产物时如何选择，以及 `--file` 的相对基准。
- 决定：无 `--file` 时选择第一个实际存在的 bands，其次第一个实际存在的 eigen；`--file`
  相对当前工作目录解析并覆盖默认选择，但仍校验文件头。
- 影响：`bands extract`、T04 产物模型和测试。

## OQ-4 `unavailable` 的语义

- 问题：真实 bands eigen 的 k 权重/占据是 `unavailable`，与“缺失值报错”如何协调。
- 决定：ARES 明确写出的 `unavailable` 对可选字段映射为 `None`（JSON null、CSV 空字段）；
  必需数值字段缺失/非有限/错列仍失败。
- 影响：EigenData、Dataset、设计 7.6 和测试。

## OQ-5 bands schema 1 的自旋

- 问题：schema 1 没有 spin 列，输出是否应包含自旋。
- 决定：model 和 Dataset 使用隐式 spin 1；metadata 记录 `source_schema` 和
  `nspin=1`。
- 影响：BandRow、导出列和筛选。

## OQ-6 Dataset/导出契约

- 问题：设计只固定了顶层 JSON 字段和 CSV 注释头的语义，未固定列顺序/元数据键。
- 决定：列顺序和 metadata 键按设计第 6 节固定；JSON `columns` 为 `{name, unit}` 数组，
  CSV/TSV 使用四个注释行加列名行；`kind` 为 `eigen`/`bands`。
- 影响：`core/schemas`、`core/export`、后续 T06/T07 导出和测试。

## OQ-7 ARES line 路径混合数组

- 问题：真实 ARES line k 路径的 `path` 数组混合字符串和数值，标准 `toml` 解析器拒绝。
- 决定：`config.load` 先走标准 TOML，遇到同质数组错误时使用兼容解码器，只放宽数组元素类型
  检查；名称/枚举/标量规则仍由 vocabulary 校验。T13 生成仍输出 ARES 原生写法。
- 影响：`ares/config.py`、真实夹具、T09/T13 后续读取。

## OQ-8 空筛选结果

- 问题：筛选条件合法但没有匹配行时，输出空数据集还是报错。
- 决定：`InputError`（退出码 3），并提示放宽筛选条件；不输出空文件/空数据集。
- 影响：`filter`、CLI 和测试。
