# T02-VOCABULARY 设计

- 状态：已完成（R2）
- 任务：`T02-VOCABULARY`
- 依据：[总体设计](ARES_TOOLS_DESIGN.md)第 5 节、[软件架构](SOFTWARE_ARCHITECTURE.md)第 5 节、
  [源码架构](SOURCE_ARCHITECTURE.md)、[任务拆分](TASKS.md)
- 范围：`ares/vocabulary.py` 和对应测试
- 非目标：文件读写、完整 ARES 科学校验、配置任务语义、布尔/枚举之外的任意值语义

## 1. 目标

提供一个不依赖 ARES 可执行文件或 ARES 源码的输入词表层：

- 冻结 ARES 输入的大写名称、规范小写名称、表作用域、布尔键和枚举编号。
- 解析时接受大写官方名称和规范小写名称，枚举值接受 ARES 枚举词或数字；内部得到规范小写模型。
- 生成或重写时一律输出大写名称和数字枚举。
- 为后续 `config`、`kpoints` 提供统一的名称、枚举、布尔和 XC 选择器转换。

## 2. 数据覆盖

词表按 ARES 输入规范独立整理成 Python 数据表，不复制 ARES 源码：

- 29 个表作用域（根、`control`、`control.statistics`、`species`、`system`、`system.dipole`、
  `system.esm`、`system.magnetization`、`symmetry`、`electrons`、`ions`、`ions.fix`、`cell`、
  `advanced` 及其子表、`output` 及其子表、`optics`、`kpoints`、`wannier` 及其子表、
  `parallel`）。
- 254 组大写官方名称与规范小写名称的对应关系。
- 53 个枚举键和 189 个 `数字=规范名称` 编号对。
- 34 个 ARES 输入的布尔路径。
- 3 个数组枚举键（`output.rho_formats`、`output.electrostatic.quantities`、
  `output.electrostatic.formats`）。
- 7 个已知历史拼写只用于生成明确的拒绝诊断，不进入支持表。
- `input_dft`、`xc_backend`/`libxc`、`VDW` 等需要特殊处理的选择器规则。

历史非规范写法不进入支持表。ARES 后续新增名称或枚举变体时只追加，不重排既有编号；更新
覆盖记录和测试，不修改已发布编号的含义。

## 3. 输入名称规则

### 3.1 支持形式

- 块名和键名：
  - 接受 ARES 官方大写名称，例如 `[CTRL]`、`[[SPEC]]`、`[KPTS]`、`CALC`、`POTSRC`；
  - 接受对应的规范小写名称，例如 `[control]`、`[[species]]`、`[kpoints]`、`calculation`、
    `startingpot`；
  - 嵌套表逐层解析，例如 `[CTRL.STATS]` 与 `[control.statistics]`。
- 同一表内同一字段的两种写法不能同时出现；出现则报 `InputError`，指出冲突的两个名称。
- 已知字段若出现在错误的作用域中，报 `InputError` 并给出所属路径提示。
- 其他拼写不作为支持形式：能被识别为已知名称的错误大小写时给出正确写法提示；已知历史拼写
  明确报输入错误；不能识别的名称按未知字段保留并报告。
- 未知字段不静默丢弃：保留原名称和值，并通过报告接口列出；`config check` 后续可以报告它们。

### 3.2 枚举值

- 枚举键的值接受 ARES 枚举词或永久数字编号，例如 `CALC = "scf"`/`CALC = 0`、
  `KMODE = "gamma"`/`KMODE = 0`。
- 解析时把枚举词和数字都转为内部规范枚举值（字符串）；生成时再转回数字。
- 未知枚举词报错；错误提示列出该键的合法 `编号=名称`。
- 数组枚举（如 `OUTPUT.RHO_FORMATS`）逐元素转换和校验。
- 越界编号、非整数枚举值报 `InputError`。

### 3.3 布尔值和数组

- 布尔键解析接受 TOML `true`/`false` 和 `1`/`0`，内部值为 `bool`；生成一律写 `true`/`false`。
- 字符串、路径、标签、前缀等值不做大小写或文本转换。
- 布尔值不能被当作枚举值处理，枚举数字也不能被当作布尔值处理（注意 Python 中 `bool` 是
  `int` 子类，检查顺序要先判断 `bool`）。

## 4. 特殊选择器

### 4.1 `input_dft`、`xc_backend` 和 `libxc`

- 后端：
  - `XCBACK`/`xc_backend` 接受数字 `0`/`1` 或枚举词 `builtin`/`libxc`；
  - `LIBXC`/`libxc` 的布尔值解析接受 `true`/`false`/`1`/`0`；
  - 两者同时提供且指向不同后端时报冲突；相同则内部只保留规范键 `xc_backend`。
  - 未提供时数值 `input_dft` 按 builtin 解释。
- `input_dft` 接受 ARES 的特殊形式：
  - 内置数字：`1=pbe`、`2=pbe0`；
  - libxc 数字：`402=b3lyp`、`406=pbe0`、`428=hse06`；
  - libxc 交换/关联数字对：`[101, 130]=pbe`、`[263, 267]=scan`、`[497, 498]=r2scan`；
  - 没有数字编码的名称（如 `lda`），以及 ARES 支持的名称形式（如 `hse`/`hse06`、`pz`/`sla`
    等按 ARES 规则归一）。
  - 数字与后端编号空间不匹配时报 `InputError`，提示正确的内置/libxc 编号或后端。
  - 内部值为规范功能名；生成时有数字形式则写数字/数字对，否则写名称。
- 生成时 `input_dft` 优先使用数字：builtin 的 `pbe=1`、`pbe0=2`；libxc 的 `pbe=[101,130]`、
  `pbe0=406`、`hse06=428`、`b3lyp=402`、`scan=[263,267]`、`r2scan=[497,498]`。没有对应数字
  形式的功能保留名称。

### 4.2 `VDW`

ARES 的 `VDW` 是值相关的特殊名称，按以下规则解析：

- 整数 `0`–`2` → 规范键 `vdw_corr`，再按 `vdw_corr` 枚举转换；
- 整数 `3`–`9`，或不属于旧 D2/D3 名称集合的配方名称 → 规范键 `vdw_correction`，值按特殊值
  保留（不按普通枚举编号校验）；
- `VDWCORR`/`vdw_correction` 直接使用规范键，值原样保留，由配置检查/ARES 解释配方。

`VDW` 与 `vdw_corr` 或 `vdw_correction` 的语义冲突由后续配置检查处理；词表层负责正确的规范
键和值转换。

### 4.3 其他多形式值

`wannier.projection.orbit`、`ions.fix.axes`、`species` 选择器等多形式值不在 T02 做语义转换；
它们保持原值，由后续配置任务或 ARES 解释。词表层不改变字符串内容。

## 5. 对外接口

模块提供以下稳定接口：

| 接口 | 用途 |
| --- | --- |
| `normalize_document(document) -> dict` | 把 TOML 解析后的表转换为内部规范表；接受大写或规范小写名称、枚举词或数字、布尔值；校验冲突和作用域 |
| `emit_document(document) -> dict` | 把内部规范表转换为 ARES TOML 表：大写名称、数字枚举、`true`/`false` |
| `canonical_name(scope, name) -> str` | 将大写官方名称或规范小写名称解析为内部规范名；错误大小写/错误作用域报错 |
| `uppercase_name(scope, canonical) -> str` | 将内部规范名转换为输出用大写名称 |
| `enum_code(path, word) -> int` | 内部规范枚举值转数字编号 |
| `enum_word(path, code) -> str` | 数字编号转内部规范枚举值 |
| `unknown_fields(document) -> list[str]` | 列出当前名称表不认识的字段路径，供 `config check` 报告 |

另提供只读的 `NAME_TABLE`、`ENUM_TABLES`、`BOOLEAN_PATHS`、`ARRAY_ENUM_PATHS` 数据常量供测试
和后续检查使用。表内容为不可变数据；调用方不得修改。

所有错误使用 `core.errors.InputError`，消息包含字段路径、期望形式和修复提示；词表模块不做
文件 I/O，不导入 `ase`/`matplotlib`/`scipy`/`spglib`。

## 6. 解析/生成边界

```text
TOML 文本/解析表
   │ normalize_document（接受大写或规范小写名称，枚举词或数字，true/false/1/0）
   ▼
内部规范表（规范小写名称、内部规范枚举值、bool）
   │ emit_document（大写名称、数字枚举、true/false）
   ▼
ARES TOML 表
```

- 读取和生成共用同一份名称/编号数据，避免两套表。
- 内部规范模型是唯一供 `config`、`kpoints`、后续检查使用的形式。
- 写回时未知字段保持原样；已知字段一律转为大写名称和数字枚举。
- 不读取或写入文件；不处理 TOML 语法错误（由 `toml` 和调用方处理）。

## 7. 测试设计

- 数据覆盖：29 个作用域、254 组名称、53 个枚举键、189 个编号对、布尔键。
- 大写名称和规范小写名称、枚举词和数字都解析到同一内部模型；生成结果一律大写、枚举为数字、布尔为
  `true`/`false`。
- 同表大小写冲突、错误大小写、错误作用域、未知字段报告。
- 枚举词和数字接受、未知枚举词/越界/类型错误、数组枚举逐元素转换。
- 布尔 `1`/`0` 与 `true`/`false` 的接受和写出。
- `input_dft` 内置/libxc 编号、数字对、名称、后端冲突和编号空间错误；`xc_backend`/`libxc`
  冲突；`VDW` 数字分支。
- `normalize_document` 不修改输入对象；字符串值（路径、标签、前缀）保持原样。
- 不依赖 ARES、`ase`、`matplotlib`、`scipy`、`spglib`。

## 8. R 阶段

| 阶段 | 交付 | 退出条件 |
| --- | --- | --- |
| R0 | 本设计、T02 三件套、覆盖范围确认 | 已完成 |
| R1 | 数据表、名称/枚举/布尔转换、特殊选择器、测试 | 已完成 |
| R2 | 契约文档同步、完整检查、与后续模块接口验证 | 已完成 |

## 9. 待确认问题

见 [T02-VOCABULARY_OPEN_QUESTIONS.md](../open-questions/T02-VOCABULARY_OPEN_QUESTIONS.md)：
历史写法已决定不兼容，未知字段已决定保留并报告；其余行为按本设计和总体设计执行。
