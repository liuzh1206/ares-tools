# T42-INPUT_DRIVEN_MENUS 开放问题

- 设计：[T42-INPUT_DRIVEN_MENUS](../architecture/T42_INPUT_DRIVEN_MENUS.md)
- 状态：已决（任务已完成）

## 已决定

### OQ-01 输入状态要读哪些参数

- 决定：读取计算类型、prefix/outdir、kpoints、nbnd、nspin、lspinorb、`[output]`、
  `[pao]`；PAO 最小输入按快照读取有效 `[output]`/`[kpoints]`；EPC 读取 calcType、
  calcMethod、calcRun、功能开关和 Tc 搜索。
- 理由：这些参数决定结果可用性、菜单可编辑设置和生成输入的控制块；其他源状态继续由
  后端复制/继承，不新增伪造字段。
- 影响：`ares/input_state.py`、`ares/postprocess.py`、菜单和测试。

### OQ-02 输入缺失或不可解析

- 决定：缺失输入保持现有手工行为；存在但不可解析的输入显示错误，不使用半解析状态。
- 理由：不破坏原有“手工填写配置路径/前缀”的用法，同时避免把损坏输入静默当作无输入。
- 影响：菜单同步、摘要、错误提示和失败重试测试。

### OQ-03 数字和名称选择

- 决定：显示可用 kind 编号；输入支持 `1,2`、`1-3`、空格/逗号混用，也接受完整 kind
  名和唯一前缀；数字按当前显示列表。
- 理由：满足用户要求的数字/范围选择，同时保留原有输入 kind 名的习惯。
- 影响：`cli/menu` 选择解析和提示文本；PAO 任务数字选择保持原行为。

### OQ-04 默认选择

- 决定：有效输入且可用 kind 非空时默认全选；无输入或不可解析时保持旧默认（PAO
  `bands`、EPC `phonon-spectrum`、DOS `total`；bands 无输入保持自动）。
- 理由：直接落实“根据输入打开情况同时做多个后处理”，同时兼容旧表单。
- 影响：菜单 draft 同步与默认值测试。

### OQ-05 多 kind 输出

- 决定：单 kind 保持现有 stdout/默认文件/默认图片名；多 kind 时 `-o` 为输出目录，省略
  则写当前目录，每 kind 一个文件；`--file` 仅允许一个 kind。
- 理由：不能把多个表混到 stdout 或一个图片文件；保持单 kind 兼容。
- 影响：CLI 结果 handler、输出命名、`--force` 和测试。

### OQ-06 没有 `--kind` 时的输入推导

- 决定：PAO 在存在有效输入且无 `--file` 时按可用 kind；EPC 只在显式 `--config` 时推导；
  bands/DOS/optics 保持原默认。
- 理由：PAO/EPC 原来就要求 `--kind`，输入推导不改变已有成功路径；bands/DOS/optics 的
  默认值已长期稳定，不在本任务扩大变化。
- 影响：PAO/EPC handler、EPC parser/菜单。

### OQ-07 生成表单回填范围

- 决定：NSCF 回填 kpoints/NBND/源 PAO/optics 设置；PAO projection/UV 回填源 PAO 设置和
  NBND；PAO properties 与 EPC input 显示源状态，但不从源推断用户任务/网格。只回填未被
  手动编辑的字段，未显示源设置保留。
- 理由：遵循菜单规则 7（只自动填可编辑设置、保留未显示源设置），不把源输入中的任务
  选择冒充为用户新选择。
- 影响：`actions_nscf.py`、`actions_pao.py`、`actions_epc.py`、菜单测试。

### OQ-08 EPC 结果输入

- 决定：EPC extract/plot 增加 `--config` 读取 ARES-EPC 控制输入；菜单显示该字段。EPC 不
  使用 ARES prefix/outdir 定位，仍用固定文件名。
- 理由：EPC 结果的 kind 可用性来自控制输入，但数据定位规则不变。
- 影响：EPC parser/handler、结果菜单、USAGE。

### OQ-09 不支持的结果

- 决定：输入启用了工具未注册的 PAO/ARES-EPC 输出时不列出，不猜测未知文件名。
- 理由：遵守“不猜 ARES 文件名/格式”和“只提供可做的后处理”。
- 影响：可用性函数和文档。

### OQ-10 最小 PAO 输入生成

- 决定：留给 `T43-PAO_MINIMAL_INPUT`；本任务只读取并按快照解析已有最小输入。
- 理由：生成行为改变独立，避免把输入读取和写出规则混成一个不可审查的大改动。
- 影响：T42 不修改 `generate_pao_config` 的输出来使其最小化；T43 负责。

## 非阻塞

本任务没有阻塞当前实现的未决问题。后续若 ARES/ARES-EPC 新增结果 writer 或任务连接，
按新任务补充映射和夹具。
