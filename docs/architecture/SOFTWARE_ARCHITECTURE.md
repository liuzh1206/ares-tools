# ares-tools 软件架构

- 状态：已确认（2026-12-24）
- 依据：[ares-tools 设计方案](ARES_TOOLS_DESIGN.md)
- 适用：`src/ares_tools`、`tests/` 和发布到 PyPI 的纯 Python 包
- 说明：本文冻结模块边界、数据流和对外契约；实现细节可以调整，改变接口语义时同步更新本文和设计。

## 1. 架构目标

1. 输入侧支持 ARES TOML 的大写官方写法与规范小写写法，枚举值接受 ARES 枚举词或数字；内部
   转换为规范模型；生成时一律输出大写块名/键名和数字枚举。
2. 输出侧只消费 ARES 的报告和文档化数据文件，不猜文件名、不解析 `.log` 获取科学数据。
3. 解析、导出和绘图彼此分离：解析器产出带版本和单位的类型化数据，导出只改变表示形式，
   绘图只消费已解析数据。
4. 所有运行入口在非交互环境严格退出，错误可定位到文件、字段或产物，并给出可执行的修复提示。
5. 保持纯 Python、`src/` 布局；ASE 和 matplotlib 是基础依赖，但只在需要的命令分支中加载，
   避免导入包时承担全部启动开销。

## 2. 关键决策

| ID | 决策 |
| --- | --- |
| A-01 | 包是纯 Python 库加 `arestools` 命令行；CLI 只做参数解析、交互和退出码映射，不承载业务逻辑。 |
| A-02 | ARES TOML 的读写规则由单一词表模块 `ares/vocabulary.py` 承担；词表按 ARES 输入规范独立维护，不散落在各模块。 |
| A-03 | ARES TOML 解析接受大写官方写法和规范小写写法，枚举值接受 ARES 枚举词或永久数字编号；生成一律使用大写块名/键名和数字枚举。布尔解析接受 `true`/`false` 或 `1`/`0`，生成使用 `true`/`false`；同一表内不能同时出现同一字段的大小写两种写法。 |
| A-04 | 内部领域对象使用规范名、内部枚举和明确的单位后缀；ARES 数字编号只出现在词表/序列化边界，不进入领域 API。 |
| A-05 | 内部 `derive_config`/`build_derived_config` 为 `nscf` 和 PAO 保留源配置复制语义；公开的 `nscf` 只接受匹配的 SCF 来源，保持结构、赝势映射、XC、nspin、cutoff 和 FFT grid 等源态参数，k 点/optics 可直接生成或用补充片段。派生配置不继承源 `[output]`，而是按目标任务写自己的 `[OUT]` 基础；补齐缺失的 `[SYS]`/`[ELEC]`/`[SYMMET]` 和任务默认，移除固定势源 `FORCES`/`STRESS`，PAO 目标不写 `[OUT]`。 |
| A-06 | 运行输入配置默认是 `<dir>/ares.toml`，可用 `--config FILE` 指定；报告固定为 `<outdir>/<prefix>.json`（schema 1）。`inspect` 以报告 `artifacts` 为产物依据；所有现有和后续 `extract`/`plot` 数据后处理优先按输入配置的 outdir/prefix 定位，报告缺失时允许按规范文件名查找；只给 outdir 搜索且存在多个不同 prefix 时报错，`--file` 是最后的显式兜底；新增命令必须复用同一 resolver。`ares-pao` 结果使用 prefix 和规范文件后缀；ARES-EPC 结果使用同一 resolver 的固定文件名模式。菜单自动填入可识别的 prefix，多 prefix 且未指定时把 Prefix 字段显示为错误色。 |
| A-07 | 数据导出有独立的数据契约（schema、kind、单位、列、行），与 ARES 输入名称/编号体系分离；ARES 的数字自旋、1-based 索引等原始约定在列元数据中保留。 |
| A-08 | 第一版不提供 `--with-ares` 校验入口，不运行 ARES、DFT 或作业系统；完整配置校验由用户显式运行 ARES。 |
| A-09 | 第一版 `config apply` 只处理顶层 section；嵌套表或无法安全保留注释的片段明确报错。 |
| A-10 | `matplotlib` 是基础依赖；绘图入口按需导入，无显示环境使用 `Agg`。缺失 matplotlib 属于基础安装损坏，不映射为可选依赖退出码 6；解析、导出、配置和 k 点模块不在导入时强制加载绘图。 |
| A-11 | 当前输入生成覆盖 ARES 全部计算任务（Wannier 除外）：`scf`/`relax`/`vc-relax`/`md` 由 `config init` 从 `ares.cell` 直接初始化；`nscf`/`bands`/`dos`/`pdos`/`optics` 由 `nscf` 从现有 SCF 输入派生，k 点/optics 可直接生成或用补充片段。固定势目标保留 SCF 来源和源态参数匹配。`md` 当前被 ARES 拒绝，生成时给出可见警告；PAO 投影/ACBN0 由 T23 生成，PAO 三阶段入口与独立 `ares-pao` 性质输入由 T24 从已有 PAO 模型生成，`nscf --attach-pao` 生成附加 PAO 的 NSCF 输入。ARES-EPC 控制输入由 `epc input` 生成（T38），当前只支持 `dftCode=ares`。 |
| A-12 | `config init` 生成配置时默认 `PREFIX` 为 cell 物种标签与原子数按顺序拼接的字符串（如 `Si2O2`），默认 `OUTDIR = "out"`；`--prefix`/`--outdir` 可覆盖，生成文件显式写入这两个字段。 |
| A-13 | 交互菜单中带设置项的操作使用状态化表单：`Current settings` 常驻、草稿在菜单会话内保留、失败返回同一表单、成功后退出；nscf/PAO 等任务专属设置必须显示已生效值。SCF/relax、NSCF、PAO 和 EPC 输入生成前确认并显示 `--dry-run` 预检 note/warning，只有 warning 默认 `[y/N]`、note 或无 warning 默认 `[Y/n]`；note 不生成 warning HINT。字段和摘要按必填未设置红色、用户设置绿色、默认不染色、需要用户确认的 warning 黄色显示。菜单仍只打印等价命令并调用 `main(argv)`。 |
| A-14 | 输入生成启用任务或功能开关时补齐缺失的基础默认参数；显式来源/CLI/菜单值优先。只使用所属程序公开的默认值，不伪造自动值，不为关闭的功能写 `false`。PAO 性质默认值、ARES-EPC 功能/方法默认值都是该规则的实现。生成输入带行内字段注释：ARES TOML 和 ARES-EPC 都把注释放在参数值后，分别对齐到第 32 列和第 40 列（ARES-EPC 解析器也接受 `#`/`!` 整行注释），注释表由 `ares/input_comments.py` 统一提供；Python 输入 API 默认带注释并支持 `comments=False`；枚举字段写明数值码含义。 |
| A-15 | 菜单读取输入配置后解析计算状态（calculation、prefix/outdir、kpoints、nbnd、nspin、output、pao）；最小 PAO 输入按 ARES2026 快照规则取有效状态。结果菜单只列出输入启用的受支持 kind，默认全选，支持数字/范围/名称多选；生成菜单只回填可编辑字段，未显示源设置仍由生成器保留。输入缺失保持手工行为，存在但无效时显示错误并保留草稿。`--kind` 可重复；多 kind 时 `-o` 为输出目录，单 kind 输出语义不变。 |

## 3. 分层与模块依赖

本节使用概念模块名；`src/ares_tools` 的精确包路径、层间依赖和新增功能的放置规则见
[源码架构与扩展原则](SOURCE_ARCHITECTURE.md)。

```text
                    ┌─────────────────────────────┐
   CLI / menu ────► │ cli                         │
                    └────────────┬────────────────┘
                                 │
          ┌──────────────┬───────┼────────┬──────────────┐
          ▼              ▼       ▼        ▼              ▼
      ┌────────┐   ┌─────────┐ ┌────────┐ ┌────────┐  ┌──────────┐
      │config  │   │kpoints  │ │ artifacts│ │bands/  │  │plotting  │
      │        │   │         │ │         │ │dos/optics│ │          │
      └───┬────┘   └────┬────┘ └───┬────┘ └───┬────┘  └────┬─────┘
          │             │          │           │            │
      ┌───▼─────────────▼──────────▼───────────▼────────────▼─────┐
      │ vocabulary (ARES 大写名称/编号) schemas (数据版本/列/单位) │
      │ structures/结构编辑            errors (错误/退出码)          │
      └────────────────────────────────────────────────────────────┘
```

依赖方向：

- `cli` 可以依赖所有业务层；业务层不得反向依赖 `cli`。
- `ares.config` 和 `ares.kpoints` 通过 `ares.vocabulary` 处理 ARES 文本规则；`ares.kpoints`
  还可使用 `ares.structures`。
- `ares.artifacts` 依赖 `ares.config`、`ares.vocabulary`、`core.schemas`，是唯一的运行产物
  发现入口。
- `run.py` 是跨域薄门面，可依赖 `ares.artifacts` 和 `results`，只绑定运行位置并转发现有
  函数；其他域模块不依赖它，也不在门面里增加新的定位或解析规则。
- `results.bands`、`results.dos`、`results.optics` 依赖 `core.schemas` 和 `core.errors`，
  只接收已解析的路径，不自行找文件。
- `plotting` 依赖解析器的数据模型和 `core.errors`，不读取原始 ARES 文件。
- `ares.structures` 负责 ares.cell 读写和结构模型；`ares.structure_edit` 负责结构几何编辑；
  `ase` 只在 `ares.kpoints` 的自动路径分支和结构真空/居中操作中按需导入。

`core.schemas` 与 `ares.vocabulary` 的边界：

- `vocabulary` 管 ARES **输入**的名字和值：大写与规范小写名称、表作用域、枚举永久编号和
  布尔键；解析接受两种规范名称写法和枚举词/数字。
- `schemas` 管 ARES **输出**的数据契约：报告和 `.bands.dat`/`.eigen.dat`/`.dos.dat`/
  `.pdos.dat`/`.optics.dat` 的 schema、列、单位和导出格式。

## 4. 模块接口

接口名称在实现时可以细化，以下职责和调用关系冻结。

| 模块（源码路径） | 职责 | 主要接口（语义） |
| --- | --- | --- |
| `cli/main.py`、`cli/parser.py`、`cli/commands/` | 入口、argparse 子命令、TTY 判断、错误到退出码映射 | `main(argv) -> int`；parser 绑定 handler；每个 handler 调用一个业务函数 |
| `core/errors.py` | 错误层级、退出码常量和带有修复建议的消息 | `AresToolsError` 及用法/输入/产物/I/O/可选依赖子类 |
| `core/fs.py` | 路径解析、原子写入、备份、stdout/文件输出 | 安全的写入和替换辅助 |
| `core/schemas.py` | 数据契约、schema、列、单位和导出格式 | `Dataset`/`ColumnSpec`、schema 常量和校验辅助 |
| `core/export.py` | CSV/TSV/JSON/`.dat` 写出 | 从 `Dataset` 渲染 CSV/TSV/JSON 或空格分隔的 `.dat` |
| `core/toml_render.py` | 生成 TOML 的可读渲染 | 双层数组逐项换行、标量数组单行 |
| `ares/vocabulary.py` | ARES 大写/规范小写名称与枚举编号的唯一事实源 | 大写或规范小写名称转内部规范名；解析表作用域；枚举词或数字转内部值；输出大写名称和数字 |
| `ares/config.py` | 读取、生成、派生、检查和安全合并 TOML | `load`、`build_init_config`、`build_derived_config`、`build_pao_config`、`generate_pao_config`、`apply_fragment`、`check_config_document`、`render_toml` |
| `ares/input.py` | 可写的 ARES 输入对象、模板包装和参数路径编辑 | `AresInput`、`set`/`get`/`append`/`remove`、自动建块、写出前本地检查 |
| `ares/epc.py` | ARES-EPC 控制输入模型、键清单、生成和可写对象 | `EpcInput`（`load`/`from_ares`/`from_superconductor`/`set`/`write`）、`build_epc_input`、`EPC_INPUT_KEYS`、默认方法和默认文件名 |
| `ares/kpoints.py` | 生成 `[kpoints]` 片段和路径 | `generate_fragment`、`parse_manual_path`、`auto_path` |
| `ares/pao.py` | PAO 三阶段字段分类、模型来源检查、最小 PAO 输入判定、常用默认值和性质输入合并 | `merge_pao_properties`、`apply_pao_model_defaults`、`check_pao_model_source`、`is_minimal_pao_input`、`validate_pao_model_intent` |
| `ares/input_state.py` | 读取 ARES 输入的计算状态；按 ARES2026 规则读取最小 PAO 输入的快照有效视图 | `AresInputState`、`load_input_state`、`effective_input_document`、`merge_snapshot` |
| `ares/postprocess.py` | 把输入状态映射到受支持的原生、PAO、ARES-EPC 结果 kind | `available_*_kinds` |
| `ares/structures.py` | 读写 ares.cell 结构 | `read_structure`、`parse_structure`、`render_structure`、`write_structure`；保留物种分组和运动标志 |
| `ares/structure_edit.py` | 结构几何编辑 | `supercell`、`fix_atoms`、`vacuum`、`align_z`；不改变 `Structure` 模型语义 |
| `ares/artifacts.py` | 由默认配置、报告和显式参数解析运行上下文和产物 | `resolve_run`、`find_artifact`、`inspect_run` |
| `run.py` | 位置绑定的运行/结果门面 | `AresRun`（`inspect`/`inspect_payload`/`results`）、`ResultReader`（`bands`/`dos`/`pao`/`epc` 等） |
| `results/bands.py` | 读取、筛选和导出能带/本征值 | `read`、`filter`、`to_dataset` |
| `results/dos.py` | 读取、筛选和导出 DOS/PDOS | `read_total`、`read_projected`、`to_dataset` |
| `results/optics.py` | 读取和导出光学介电表 | `read`、`to_dataset` |
| `results/pao.py` | 读取和导出 `ares-pao` 文本结果表 | `read_dataset`、`read_table`、`read_pao_eps` |
| `results/epc.py` | 读取和导出 ARES-EPC 文本/YAML 结果 | `read_dataset`、`read_table`、声子/热力学/alpha2F 数据模型 |
| `plotting/` | 用 matplotlib 输出图片；matplotlib 是基础依赖 | `plot_bands`、`plot_dos`、`plot_optics`、`plot_phonon_spectrum`、`plot_phonon_dos`、`plot_phonon_thermal`、`plot_alpha2f` |

### 数据模型

- `Structure`：标题、Bohr 晶格、物种标签/物种下标、分数坐标、逐原子逐轴运动标志（缺省全部
  自由）和可选来源路径；提供 Å/Cartesian 只读派生属性，读取后不写回。
- `AresInput`：可写的 ARES 输入；内部保存规范化模型，按路径修改参数并自动建块，写出时转成
  ARES 大写名称、数字枚举和布尔形式；`render`/`write` 默认带字段注释，可传 `comments=False`。
- `EpcInput`：可写的 ARES-EPC `key = value` 控制输入；键受 ARES-EPC 注册表校验，按
  ARES-EPC 的简单键值文本写出；生成时按 `EPC_PROFILE_DEFAULTS` 写常用配置，启用功能/方法时
  再按 `EPC_FEATURE_DEFAULTS`/`EPC_METHOD_DEFAULTS` 补缺失基础参数；`render`/`write` 默认带
  字段注释，可传 `comments=False`。
- `AresInputState`：只读输入状态视图；含计算类型、prefix/outdir、kpoints、nbnd、nspin、
  lspinorb、output、pao 和 PAO 快照有效视图。它不发现结果文件，也不解析科学结果。
- `RunContext`：运行目录、输入配置路径、报告路径、`prefix`、`outdir`、`calculation`、`status`、
  是否存在报告和产物清单。
- `AresRun`/`ResultReader`：位置绑定门面；只保存 `directory`/`config`/`prefix`/`outdir`，
  按需转发运行检查和结果读取，不缓存科学数据。
- `Artifact`：`kind`、路径、是否存在、所属报告/显式来源；`kind` 使用稳定的内部标识，不把
  文件名猜测结果当事实。
- 解析结果：`BandData`、`EigenData`、`DosData`、`PdosData`、`OpticsData`。字段名必须带单位
  后缀（如 `_ha`、`_ev`、`_bohr`），并保留 ARES 的 1-based 索引和自旋编号约定。PAO/EPC
  的通用表用 `PaoTable`/`EpcTable`，需要筛选或绘图时再转领域模型；PAO epsilon 由
  `PaoEpsData` 供光学绘图使用，EPC 声子/热力学/alpha2F 使用各自数据模型。
- `Dataset`：导出层的中立表示，含 `schema`、`kind`、`metadata`、`columns`、`rows`；CSV/TSV/JSON/`.dat`
  都从它生成，绘图不经过它。

## 5. ARES 词表与输入格式规则

### 5.1 上游和覆盖

`ares/vocabulary.py` 的词表按 ARES 输入规范独立维护，不包含 ARES 源码。大写法是 ARES 官方
推荐写法，小写规范写法也支持解析；枚举值接受 ARES 枚举词或数字。词表包含：

- 大写块名/键名及作用域；每个名称在每个作用域内唯一。
- 枚举永久编号及每个枚举键的数字代码。
- 布尔键和 `input_dft` 等特殊选择器。
- 参数语义与允许组合以 ARES 输入/输出规范为准，并以真实 ARES 输出/输入验证。

仓库内保存独立的 Python 数据表（大写名称、枚举编号和布尔键），记录覆盖范围和未支持项。
ARES 新增键或枚举变体时只能追加名称和编号，不能重排既有编号；同步词表时更新覆盖记录和
对应测试，不修改已发布编号的含义。ARES 的其他输入写法不属于支持范围。

### 5.2 读取规则

对任意 ARES TOML 输入或片段：

1. 先用 TOML 解析器解析，再按**表作用域**把大写名称或规范小写名称转换为内部规范名称；
   路径、标签、前缀等字符串值保持原样。
2. 块名和键名接受 ARES 大写名称或对应的规范小写名称；嵌套表同理。其他拼写明确报错。
   同一表内同一字段同时出现大小写两种写法时报冲突。
3. 枚举键的值接受 ARES 枚举词或永久数字编号；数组枚举（如 `OUTPUT.RHO_FORMATS`）逐元素
   处理。未知枚举词、越界编号报错并列出该键合法的 `编号=名称`。
4. 布尔键接受 `true`/`false` 或 `1`/`0`，生成写 `true`/`false`；路径、标签、前缀等字符串
   保持 TOML 字符串。
5. `input_dft` 是特殊选择器：接受数字内置/libxc 编号、libxc 数字对，或没有数字编码的名称
   （如 `"lda"`）；内置与 libxc 编号空间不混用。`xc_backend` 使用数字枚举。
6. 未知字段不静默丢弃，保留并报告；未知枚举词、大小写冲突和其他不支持的输入写法按输入
   错误处理。

读取在内部产生规范小写名和规范枚举值，仅用于分析和派生；写出时仍按 5.3 节使用大写名称和
数字枚举。

### 5.3 写入规则

所有由本工具生成或重写的 ARES TOML（`config init`、`nscf`、`kpoints generate`、
`config apply` 插入/替换的片段）使用：

```toml
[CTRL]
CALC = 2
STRUCT = "ares.cell"
POTSRC = 2

[[SPEC]]
LABEL = "Si"
PSEUDO = "Si.UPF"

[SYS]
DFT = 1
OCC = 1
SMEAR = 0
VDW = 0

[KPTS]
KMODE = 1
KGRID = [4, 4, 4]
KSHIFT = [0, 0, 0]
```

- 块名和键名使用 ARES 大写名称；嵌套表逐层写大写名称，例如 `[CTRL.STATS]`。
- 枚举键写永久数字，例如 `CALC = 0`、`POTSRC = 2`、`KMODE = 4`、`OCC = 1`、`SMEAR = 0`、
  `VDW = 0`；输入同时接受 `"scf"`、`"file"`、`"automatic"` 等 ARES 枚举词。
- `input_dft` 按 5.2 节写数字形式或 ARES 定义的词形；`xc_backend` 这类枚举写编号
  （`XCBACK = 0`/`1`）。
- 布尔值写 `true`/`false`；路径、物种标签、前缀写 TOML 字符串；数组写 ARES 要求的 TOML 数组。
- 不写出小写规范名或其他输入写法；不写 `LIBXC` 和 `XCBACK` 两套重复键。
- 输出节顺序固定为 `[CTRL]`、`[[SPEC]]`、`[SYS]`、`[ADV]`/`[SYMMET]`、`[ELEC]`、
  可选 `[ION]`/`[LATT]`、`[KPTS]`、`[OUT]` 等设计需要的顺序；`[SYS]`、`[SYMMET]` 和
  `[ELEC]` 是生成输入的基础节，其余已存在节保持原顺序，保证 diff 稳定。

`config apply` 面对用户已有文件时：

- 对目标文件做文本级解析，按规范 section 身份判断是否同名；大写写法和规范小写写法视为同一
  节（如 `[KPTS]` 与 `[kpoints]`）。
- 未触及的 section 保留原文本和注释；新增或替换的 section 在插入前转换为大写名称和数字
  枚举，因此新写入内容符合 5.3 节。
- 同一 section 已存在且没有 `--replace` 时拒绝；无法安全识别的嵌套表、数组表或 inline table
  明确报错并保留原文件。

### 5.4 校验边界

`config check` 使用同一词表检查语法、名称作用域、同表大小写冲突、枚举词/编号、布尔值、不支持
的输入写法、类型、必需 section/key 和生成器内部一致性。它不是 ARES 的完整科学校验：不改写
用户未明确要求修改的字段，不判断赝势、截断、网格或源态兼容性，也不运行 ARES。

## 6. 配置子系统

### 6.1 `config init`（自包含任务）

输入为显式 `--task scf|relax|vc-relax|md` 和 `--kpoints` 片段，以及可选的结构、物种到赝势映射、赝势目录、
`--input-dft`/`--xc-backend`/`--nspin`/`--ecut`/`--erho`/`--fft-grid`。省略物种映射时默认
`<LABEL>.upf`，省略赝势目录时默认 `.`；不检查文件是否存在，不自动猜泛函或物理参数。输出是
完整的最小配置，使用大写名称和数字枚举：

- `[CTRL]`：按任务写入 `CALC`（scf=0、relax=5、vc-relax=6、md=7）、`STRUCT`、`PPDIR`；
  默认 `PREFIX` 由 cell 物种标签和原子数按顺序拼成（如 `Si2O2`），默认 `OUTDIR = "out"`；
  两者可分别用 `--prefix`/`--outdir` 覆盖，并始终显式写出。
- `[[SPEC]]`：每个结构物种一项；默认 `LABEL`/`<LABEL>.upf`，或使用显式 `--species` 映射。
- `[SYS]`：默认写 ARES 基础字段 `ECUT`/`ERHO`/`NBND`/`OCC`/`SMEAR`/`DEGAUSS`，并写显式给出的
  `DFT`/`XCBACK`/`NSPIN`/`NR1`/`NR2`/`NR3` 等；显式值覆盖默认。
- `[SYMMET]`：默认写 `SYMM = true`，显式 hybrid 写 `SYMM = false`。
- `[CTRL]`：`scf`/`relax`/`vc-relax` 显式写 `FORCES = true`、`STRESS = true`；固定势任务不写。
- `[ELEC]`：写基础 `CONV`、`MAXSCF`、`BETA`。
- `[ION]`/`[LATT]`：`relax`/`vc-relax` 写基础优化器、步数和收敛阈值；`vc-relax` 写晶胞参数。
- `[KPTS]`：来自必填的 `--kpoints` 模式或片段；不提供默认 Gamma。
- `[OUT]`：按任务写基础控制（`SAVEWFC`/`SAVERHO`/`SAVEEIG`/`TRAJ`，固定势任务的
  `SAVEBANDS`/`SAVEDOS`/`SAVEOPTICS` 等）；`optics` 不写 `SAVEEIG`，PAO 目标不写 `[OUT]`。
- 生成字段带集中维护的英文行尾注释；`config init` 和 `nscf` 派生输出使用注释渲染；
  注释只在字段存在时写出，`#` 尽量按固定列对齐。包含子数组的列表逐项换行，内层数组保持
  单行。
- `md` 当前被 ARES 拒绝；生成最小模板时必须给出可见警告，不能宣称可直接运行。
- 固定势任务（nscf/bands/dos/pdos/optics）不在本命令生成；见 6.2 节。

写入前验证结构可读、物种标签与结构一致（工具层可检查的部分）、输出路径不覆盖源文件；先写
临时文件再原子替换，默认拒绝覆盖已有文件（除非明确的 `--force` 语义在实现阶段冻结）。

### 6.2 `nscf`（内部 derive）

公开入口是 `nscf`，从现有 SCF 输入生成 `nscf`/`bands`/`dos`/`pdos`/`optics` 输入，目标覆盖
固定势任务（Wannier 除外；PAO 由 T23/T24 扩展）。内部 `derive_config`/`build_derived_config`
保留为 `nscf` 与 PAO 的实现细节；`config derive` 公开入口已删除。读取源配置时接受 5.1 的
大写或规范小写名称和枚举词/数字，内部保存规范名；写出时统一转换为大写名称/数字枚举。

源配置的 `calculation` 必须为 `scf`；固定势目标不得覆盖结构、赝势映射、XC、nspin、cutoff、
FFT grid 等源态参数，尝试覆盖时直接报错并提示先生成并运行新的 SCF。任务级 `--kpoints`、
`--nbnd`、`--optics-file` 和直接 optics 参数仍可用。

| 固定势目标任务 | `CALC` | `POTSRC` | k 点 | 其他 |
| --- | --- | --- | --- | --- |
| `nscf` | `1` | `2` | 直接任意模式或 `--kpoints FILE` 片段 | 不写 `[OUT]`；不自动增大 `NBND` |
| `bands` | `2` | `2` | 直接 line/explicit 或 `--kpoints FILE` 片段 | 不写 `[OUT]`；不自动增大 `NBND` |
| `dos` | `3` | `2` | 默认沿用源 SCF 网格，可用直接 mode 或片段覆盖 | 不写 `[OUT]` |
| `pdos` | `4` | `2` | 默认沿用源 SCF 网格，可用直接 mode 或片段覆盖 | 不写 `[OUT]` |
| `optics` | `11` | `2` | 默认沿用源 SCF 网格，可用直接 mode 或片段覆盖 | 直接参数/补充 `[OPT]`；绝不写 `SAVEEIG = true` |

派生规则：

- 固定势目标保持源 SCF 的结构、赝势映射、`NSPIN`、`ECUT`、`ERHO`、FFT 网格等源态参数。
- 丢弃源 `[OUT]`，由 ARES 的 `output_policy` 默认值决定目标任务的输出（见 A-05）；如果源
  配置有显式输出开关，记录“未继承”并在输出诊断中说明。这样不会把 SCF 的保存开关带入
  固定势任务，也不会产生 `optics` 的非法 `save_eigen=true`。
- `--nbnd` 只在显式给出时写入；未给出时沿用源值或 ARES 默认，任务需要空带时打印
  “空带请检查”警告，不自动增大。
- k 点可直接生成或用片段补充；直接 k 点参数只在 `--kpoints MODE` 时有效，片段与直接参数
  不能混用。`nscf`/`bands` 缺 k 点报错，但只有 `bands` 要求 line/explicit；`dos`/`pdos`/
  `optics` 默认复用源网格，任意模式可用，`line` 只给 warning。
- 直接 k 点源文件（points/path/auto structure）与片段路径进入输出覆盖保护；`--dry-run`
  只预检并报告 warning，不写文件。
- 源中未识别的未来 ARES 字段原样保留并警告，不静默丢弃；已知字段一律按大写名称/数字重写。
- 输出是新文件，不覆盖 `--from` 源文件；注释不要求保留；原子写入并拒绝覆盖已有输出。

### 6.3 `config apply`

第一版只接受顶层 section 片段。核心流程：解析片段 → 大写输入校验 → 按 section 身份检查目标
→ 备份 → 文本边界合并 → 临时文件 → 原子替换。规则见 5.3 节和设计 5.6 节；备份使用
`ares.toml.bak` 或编号备份，不覆盖已有备份；`--dry-run` 只打印变更，`--replace` 明确允许
替换。目标文件原有注释、未知 section 和未触及的文本保持不动。

## 7. 运行、报告与产物

### 7.1 运行上下文

运行类子命令共享以下解析顺序：

1. `--dir` 取计算目录，默认当前目录；`--config FILE` 取输入 TOML，默认 `<dir>/ares.toml`
   （可由命令实现提供同一默认）。
2. 用 `vocabulary` 读取输入配置，得到规范化的 `calculation`、`prefix`（本工具生成时默认由
   cell 派生，读取既有配置且字段缺失时沿用 ARES 的 `ares` 默认）、`outdir`（本工具生成时
   默认 `out`，读取既有配置且字段缺失时沿用 ARES 的 `./` 默认，均相对输入 TOML 所在目录）
   等；`--prefix`/`--outdir` 显式覆盖。
3. 报告路径为 `<outdir>/<prefix>.json`，读取 `schema`、`calculation`、`status`、`summary`、
   `artifacts`、`input`、`initial_sampling`/`final_sampling` 等公开字段；可选的
   `g_parallel`、`artifact_digests` 当前不参与本包解析。`inspect` 要求报告
   存在且字段完整，否则报错；数据后处理在报告缺失时按 7.2 的定位规则继续，不退回 `.log`
   猜测。
4. 报告 `status` 使用 ARES 的值：`running`、`completed`、`failed`、`stopped`；收敛性看
   `summary.converged`，不把它和进程状态混为一个字段。

### 7.2 产物解析

`inspect` 的产物列表只从报告声明的 `artifacts` 列表确定，不扫描目录。`extract`/`plot`/
`pband` 等数据后处理按总体设计 7.1.1 的顺序定位：输入配置 outdir/prefix 优先；报告存在
时优先使用其声明，报告缺失或未声明时按规范文件名查找；只给 `--outdir` 搜索且有多个不同
prefix 时明确报错；`--file` 是最后的显式兜底。ARES 主要产物的已知后缀映射为：

| 内部 kind | ARES 文件名（相对 outdir） | 数据契约 |
| --- | --- | --- |
| `report` | `<prefix>.json` | report schema 1 |
| `log` | `<prefix>.log` | 只作诊断，不作为科学数据源 |
| `pao_log` | `<prefix>.pao.log` | 只作诊断，不作为科学数据源 |
| `input_snapshot` | `<prefix>.input.toml` | ARES 输入快照，不作为科学数据源 |
| `pao_model` | `<prefix>.pao.json` | PAO 模型元数据，不进入当前文本结果模型 |
| `steps` | `<prefix>.steps` | 不进入本包第一版科学解析 |
| `eigen` | `<prefix>.eigen.dat` | eigen schema 1 |
| `bands` | `<prefix>.bands.dat` | bands schema 1/2 |
| `bands_projection` | `<prefix>.bands.proj.dat` | 报告存在时记录，第一版不解析 |
| `dos` | `<prefix>.dos.dat` | DOS schema 1 |
| `pdos` | `<prefix>.pdos.dat` | PDOS schema 1 |
| `optics` | `<prefix>.optics.dat` | optics schema 1 |
| 其他 | 报告列出的其它路径 | 仅报告存在性和绝对/相对路径 |

数据后处理遇到同名/多来源冲突时优先使用报告声明的产物；`--file` 只在自动定位无法唯一确定
或用户明确覆盖时使用，并仍按对应 parser 的 schema/kind 校验。报告中的相对产物路径按输入
配置所在目录解析，绝对路径保持原样。`inspect` 对报告列出的缺失产物输出 `exists: false`，
不因此失败；需要读取该产物的命令在产物不存在、类型不支持或多个 prefix 歧义时使用退出码 4。
路径字段输出解析后的绝对路径。

`inspect` 输出可读字段和稳定 `--json` 结构；`--json` 的字段顺序和值类型属于对外契约，变更
需要更新设计/文档和测试。示例中的 `status` 采用报告原值，收敛状态单独给出。

## 8. 数据解析、导出与绘图

### 8.1 ARES 数据文件

| 数据 | 文件 | 当前 ARES schema 关键头/列 |
| --- | --- | --- |
| 报告 | `<prefix>.json` | `schema: 1`；含 `calculation`、`status`、`summary`、`artifacts`、`system`、采样报告 |
| 本征值 | `<prefix>.eigen.dat` | `# ARES eigen schema=1 energy_units=Ha,eV k_coordinate=crystal`；列 `spin k_index kx ky kz k_weight band_index eigenvalue_ha eigenvalue_ev weighted_occupation`；`k_weight`/`weighted_occupation` 可为 `unavailable` |
| 能带路径 | `<prefix>.bands.dat` | `# ARES bands schema=2 ...`（共线）或 schema 1（标量）；有 `# node` 行（ARES2026 用空格分隔，旧 tab 兼容）；列含 `k_index path_coordinate kx ky kz band_index eigenvalue_ha eigenvalue_ev spin`；schema 1 隐式 spin 1 |
| DOS | `<prefix>.dos.dat` | `# ARES DOS schema=1 energy_units=Ha,eV dos_unit=states/eV`；标量 4 列，自旋 6 列（含上/下 DOS） |
| PDOS | `<prefix>.pdos.dat` | `# ARES PDOS schema=1 energy_units=Ha,eV dos_unit=states/eV`；`# channel=...` 描述通道；列含能量、总态和 `channel_N`，自旋时追加 up/down |
| 光学 | `<prefix>.optics.dat` | `# ARES optics schema=1 energy_unit=eV tensor_order=xx,yy,zz,xy,xz,yz`；13 列 `energy_ev` + 六分量 `(eps1, eps2)`；静态零频值在 `# static_epsilon_*` 行 |

解析器必须：

- 检查首行及关键头中的 schema、单位、列顺序；不支持的 schema 明确失败。
- 对每行做字段数和数值有限性检查，不跳过坏行继续输出。
- 保留原始浮点精度，不用绘图或格式化截断；保留 ARES 的自旋编号（1/2 等）和 1-based 索引
  语义。
- ARES2026 的 `.dat` 数值行按空白分隔并按固定宽度对齐；读取器只按空白切分，不依赖 tab。
- 只接受上述来源；`.log`、`.steps`、`aresbin`、WFC、PAO 不在本包第一版科学数据范围。

### 8.2 导出

- 解析结果先转成 `Dataset`：顶层 JSON 为 `schema`、`kind`、`metadata`、`columns`、`rows`；
  CSV/TSV 带注释头（schema、kind、单位、列名、自旋信息）。
- JSON `columns` 为 `{"name": ..., "unit": ...}` 对象数组，`rows` 为按列排列的数组；CSV/TSV
  注释头为 `# schema=...`、`# kind=...`、`# columns=<JSON>`、`# metadata=<JSON>`，随后是列名
  行和数据行。
- 单位换算只作为显式列生成（例如同时导出 Ha/eV），不改变原始值；不自动缩放到 Fermi 能。
- ARES 明确写出的 `unavailable` 可选字段在数据模型中表示为缺失值（`None`），JSON 写
  `null`、CSV 写空字段；意外缺失的必需数值、不支持的值/格式版本报错，不静默降级到 legacy，
  除非实现阶段明确提供 legacy 模式和用户显式选择。

### 8.3 绘图

- `matplotlib` 是基础依赖，只在绘图入口导入；无显示环境默认 `Agg`；`--show` 仅在显式请求
  且环境支持时调用。
- 能带使用数据中的 `path_coordinate` 和 `# node` 标签，不重新计算高对称路径；DOS/PDOS 使用
  文件中的通道标签；光学按 eV 横轴。
- 绘图不写回数据、不改变单位、不进行平滑或物理修正。

## 9. k 点子系统

`kpoints` 只产出 `[KPTS]` 片段，不写完整 `ares.toml`。模式编号固定为 ARES 永久编号：

| 模式 | `KMODE` | 片段字段 |
| --- | --- | --- |
| gamma | `0` | 无其他字段 |
| automatic | `1` | `KGRID = [Nx, Ny, Nz]`；可选 `KSHIFT`（0/1） |
| spacing | `2` | `KSPACING`；可选 `KSHIFT` |
| explicit | `3` | `KPOINTS = [[kx,ky,kz,w], ...]` |
| line | `4` | `NKPTS`、`KWKPATH = [["label", x, y, z], ...]` |
| reduced | `5` | `KGEN = [[...], [...], [...]]`；可选 `KSHIFT` |

规则：

- 片段中枚举写数字，字段名写 ARES 大写名称；不含 `[KPTS]` 以外的节。
- 手动 line 路径解析 CLI 文本后写成 ARES 节点数组；至少两个节点，相邻节点不重合，节点
  可带标签或只给坐标；`NKPTS` 是每段区间数（ARES 语义），不是总点数。断开的路径不自动
  连接；需要多段时拆成多个任务或由用户显式提供合法路径。
- `reduced` 只写 ARES 的生成格点参数；不预先计算不可约点、权重或约化后的显式列表；生成
  矩阵必须有限且非奇异，shift 三项有限。
- `--auto-path` 使用 ASE 的 `Cell.bandpath(pbc=...)`；`--pbc` 默认 `1 1 1`，2D/1D 用户显式
  给出周期方向。支持非磁 1D/2D/3D 晶体；ASE 默认路径含多段时只采用第一段并发出警告，不
  拼接断点；磁空间群不在范围。
- 显式点权重必须严格为正且总和为 1（ARES 的输入校验）；工具不自动归一化，不支持时给出手工
  修改提示。
- `--output -` 的数据只写 stdout，诊断写 stderr；写文件采用原子替换。

## 10. 错误、退出码和依赖

- 期望失败使用 `core.errors` 的异常层级并在 CLI 边界映射为设计 4.4 节的退出码：
  `1` 未分类内部项目错误（基类兜底）、`2` 用法、`3` 输入/配置、`4` 产物/格式、
  `5` 写冲突/权限/I/O、`6` 保留给未来可选依赖。CLI 的帮助、错误、hint 和菜单文本使用
  英文，文档保持中文，以避免非 UTF-8 输出环境的编码兼容问题。
- 错误消息包含对象（文件、字段、任务）、期望与得到的内容、下一步命令/修改建议；不输出
  只有 `failed` 的提示。
- ASE 和 matplotlib 是基础依赖，只在需要分支导入；它们的缺失不作为可选依赖退出码 6 处理。
  `spglib` 不被直接导入。测试在基础安装中直接运行，不按 optional extra 跳过。
- 不可预期的内部异常可以由 Python 默认处理，但不能被伪装成成功退出码；测试覆盖已知边界。

## 11. 维护、兼容与演进

- `ares/vocabulary.py` 是 ARES 输入规则的兼容层；ARES 输入规范增加或调整大写名称、编号时只
  追加登记，不重排或静默改已发布编号。
- 解析器按 ARES 数据的 schema 版本和文件头判断兼容性；新 schema 明确失败或新增专用 parser，
  不猜测列含义。
- 导出 `schema`、`kind`、列名和单位是用户契约；变更按项目规范的兼容性/弃用流程处理。
- 新增模块必须说明分层位置和依赖方向，并遵守
  [源码架构](SOURCE_ARCHITECTURE.md)；禁止让 `plotting` 依赖原始文件解析，禁止让业务模块
  反向依赖 `cli`，禁止在 `ares/config`/`ares/kpoints` 之外硬编码 ARES 大写名称或编号。
- 真实 ARES 输出 fixture、来源和字段证据保存在 `tests/fixtures/` 和 `docs/testing/`；
  不使用受限 VASP 数据。

## 12. 与设计文档的对应关系

| 设计章节 | 架构落点 |
| --- | --- |
| 3 总体结构、模块边界 | 第 3、4 节 |
| 4 CLI 与退出码 | 第 4、10 节 |
| 5 配置读取/init/derive/apply/check | 第 5、6 节 |
| 6 结构与 k 点 | 第 4、9 节 |
| 7 报告、产物和提取 | 第 7、8 节 |
| 8 绘图 | 第 8.3 节 |
| 9 依赖与打包 | A-01、A-08、第 10 节 |
| 10 错误/测试/可靠性 | 第 8、10、11 节 |

## 13. 第一版非目标

运行 ARES、提交作业、WFC/WAVECAR/aresbin/PAO/PAW 增广、EBS、跃迁偶极、CIF/其它结构格式、
磁空间群路径、Wannier 输入生成、完整科学输入校验、`config apply`
嵌套表编辑。
