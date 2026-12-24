# T03-STRUCTURES 设计

- 状态：已完成（R2）
- 任务：`T03-STRUCTURES`
- 依据：[总体设计](ARES_TOOLS_DESIGN.md)第 6.1 节、[ares.cell 结构格式](../guides/ARES_CELL.md)、
  [软件架构](SOFTWARE_ARCHITECTURE.md)、[源码架构](SOURCE_ARCHITECTURE.md)、[任务拆分](TASKS.md)
- 范围：`src/ares_tools/ares/structures.py`、对应测试和 `tests/fixtures/structures/`
- 非目标：写回结构、超胞/表面、CIF/XYZ/extxyz、POSCAR 负体积/三分量缩放语义

## 1. 目标

实现 `ares.cell` 的只读解析器：

- 解析标题、缩放、晶格、物种标签、原子数、坐标模式和逐原子坐标。
- 保留物种标签、逐原子物种编号和可选的逐原子逐轴运动标志。
- 内部使用 Bohr 保存晶格和 Cartesian 坐标；同时提供 Å 与分数坐标的只读访问。
- 只接受 `ares.cell` 规则，不把 POSCAR 的负体积/三分量缩放解释带入该格式。
- 所有格式错误带原始行号，使用 `InputError`（退出码 3）。

## 2. 数据模型

`Structure` 是冻结 dataclass，所有序列字段为不可变元组：

| 字段/属性 | 含义 |
| --- | --- |
| `title` | 第一行标题原文 |
| `lattice_bohr` | 3 行晶格向量，单位 Bohr；行向量对应晶格轴 |
| `species_labels` | 物种标签，顺序与输入标签行一致 |
| `species_indices` | 每个原子对应的物种下标（0-based） |
| `positions_fractional` | 每个原子的分数坐标 |
| `movement_flags` | 每个原子的三轴自由标志，`True` 表示自由；长度等于原子数 |
| `source_path` | `read_structure` 的来源路径；`parse_structure` 为 `None` |
| `lattice_angstrom` | 晶格的 Å 只读派生属性 |
| `positions_cartesian_bohr` | 分数坐标乘晶格得到的 Cartesian 坐标，单位 Bohr |
| `positions_cartesian_angstrom` | 同上，单位 Å |
| `natoms` | 原子数 |

约定：

- `movement_flags` 始终存在并与原子数等长；输入省略运动标志时等价于三个方向全部
  `True`。输入只要写了部分原子的标志，就逐行解析，未写标志的原子仍为全自由。
- `species_indices` 是物种表下标，不根据标签推断原子序数。元素名/原子序数属于赝势和后续
  配置/结构映射的职责；`ares.cell` 的物种标签可以是自定义名称。
- 结构对象只读；不提供写回方法，不修改源文件。

## 3. 解析规则

### 3.1 行处理

- 第一行是标题，原样保留；标题行不按 `#` 注释处理。
- 标题行之后的字段按原始行号读取；空行和 `#` 开头的行跳过，行尾 `#` 之后内容忽略。
- 缺少必需字段、坐标行不足、坐标行之后仍有非注释内容时报 `InputError`。

### 3.2 缩放、晶格和单位

- 缩放因子只能是**单个正有限数**；`0`、负数、非有限值、两个或三个数值均拒绝。
- 三行晶格向量各恰好包含三个有限数；缩放后转成 Bohr 保存。
- 缩放后的晶格行列式绝对值小于 `1e-14`（Bohr³）判为退化晶格。
- 输入长度按 Å 解释；写出/对外显示 Å 时使用标准 Å↔Bohr 换算因子。
- `Direct` 坐标是分数坐标，不乘缩放因子；`Cartesian` 坐标乘缩放因子后从 Å 转成 Bohr，
  再按晶格求分数坐标。

### 3.3 物种与坐标

- 物种标签行至少一个标签；标签非空、互不重复。
- 原子数行只接受非负整数；项数必须与标签数量一致；总原子数决定后续坐标行数。
- 坐标模式取首个非空白字符并忽略大小写：`D` 为 `Direct`，`C`/`K` 为 `Cartesian`。
- 接受 `Selective dynamics` 行；存在该行时每个原子坐标行必须带三个运动标志，省略则报错。
- 不存在 `Selective dynamics` 行时，每个原子坐标行可以是：
  - 三个坐标，等价于三个方向全部自由；
  - 三个坐标加三个运动标志。
- 坐标行恰好三个数值坐标，另加 0 或 3 个标志；其他数量报错。
- 运动标志只接受 `0`/`1`/`T`/`F`，字母不区分大小写：`0`/`F` 固定，`1`/`T` 自由。
- 所有坐标和标志必须有合法有限值；错误指出行号和字段。

## 4. 接口与错误

| 接口 | 行为 |
| --- | --- |
| `parse_structure(text: str) -> Structure` | 解析 `ares.cell` 文本；格式错误抛 `InputError` |
| `read_structure(path: str \| Path) -> Structure` | 以 UTF-8 读取文件后调用解析器；读取失败抛 `FileIOError`，格式错误抛 `InputError` |

- 格式/字段/坐标/原子数/运动标志错误都映射 `InputError`，退出码 3；错误消息包含
  `ares.cell line <n>:`、字段和原因。
- 文件不存在、路径不可读等文件系统错误映射 `FileIOError`，退出码 5；无效 UTF-8 映射
  `InputError`。
- 不依赖 ARES 可执行文件、ARES 源码或 ASE/matplotlib。
- 解析器不写入文件；`read_structure` 只读打开源文件。

## 5. 测试设计

- 有效夹具：带注释和空行的 Direct 文件、带 `0/1` 或 `F/T` 标志的文件、Cartesian 文件、
  接受 `Selective dynamics` 行、混合自由/固定轴、省略标志全自由、零原子物种。
- 无效夹具/用例：负/零/三数值缩放、退化晶格、重复物种标签、物种数与原子数不匹配、
  坐标数不足或过多、未知坐标模式、非法运动标志、行尾多余内容、缺少字段。
- 校验：单位换算（Å 与 Bohr）、Cartesian↔分数坐标一致性、物种下标、运动标志、行号、
  输入对象/源文件不被修改、错误类型和退出码。
- 不依赖 ARES 可执行文件或 ASE/matplotlib。

## 6. R 阶段

| 阶段 | 交付 | 退出条件 |
| --- | --- | --- |
| R0 | 本设计、T03 三件套、夹具计划 | 已完成 |
| R1 | `Structure`、解析器、夹具和测试 | 已完成 |
| R2 | 契约文档同步、完整检查和验收记录 | 已完成 |

## 7. 已决定事项

- 内部晶格/坐标采用 Bohr；提供 Å 只读属性，供后续 ASE 路径生成使用。
- 运动标志始终保留，省略时全部为自由；不额外记录“是否写了 Selective dynamics”。
- 不根据物种标签推断原子序数；元素信息留给赝势/后续映射。
- 额外坐标行和无法识别的尾部内容拒绝，避免静默忽略输入。
