# 源码架构与扩展原则

- 状态：生效（2026-12-24）
- 适用范围：`src/ares_tools/`、`tests/` 和 `tools/`
- 相关文档：[总体设计](ARES_TOOLS_DESIGN.md)、[软件架构](SOFTWARE_ARCHITECTURE.md)、
  [开发环境](../../DEVELOPMENT.md)、[代码规范](../guides/CODING_STANDARDS.md)
- 目的：规定源码包布局、层间依赖、模块职责和新增功能的位置，使后续功能不需要重新决定结构。

## 1. 源码树

```text
src/ares_tools/
├── __init__.py              # 只暴露版本和稳定的包级名称
├── __main__.py              # python -m ares_tools 入口
├── run.py                   # AresRun/ResultReader 位置绑定薄门面
├── cli/
│   ├── __init__.py          # 导出 main，供 console script 使用
│   ├── main.py              # 入口、错误到退出码、交互菜单启动
│   ├── parser.py            # argparse 构建和子命令注册
│   ├── options.py           # 共享 CLI 选项构建和 PAO 选项元数据
│   ├── commands/            # 按领域拆分的薄 handler
│   │   ├── common.py
│   │   ├── inspect.py
│   │   ├── results.py
│   │   ├── inputs.py
│   │   ├── structure.py
│   │   └── kpoints.py
│   └── menu/                # 交互式编号菜单包
│       ├── engine.py        # 菜单引擎、表单、导航和兼容导出
│       ├── state.py         # 会话草稿状态
│       ├── tree.py          # 菜单树和 run()
│       ├── actions_*.py     # 分领域菜单动作
│       ├── pao_*.py         # PAO 参数规格和编辑菜单
│       ├── validators.py    # 菜单输入校验
│       └── formatting.py    # 颜色、摘要行和 touched 状态
├── core/
│   ├── __init__.py
│   ├── errors.py            # 错误层级和退出码常量
│   ├── fs.py                # 路径、原子写入、备份和 stdout/文件输出
│   ├── schemas.py           # 数据契约：Dataset/ColumnSpec、schema、列和单位
│   ├── units.py             # 物理单位换算常量
│   ├── toml_render.py       # 生成 TOML 的可读渲染
│   └── export.py            # Dataset → CSV/TSV/JSON/.dat
├── ares/
│   ├── __init__.py
│   ├── vocabulary.py        # ARES 大写/规范小写名称、表作用域和枚举永久编号
│   ├── structures.py        # ares.cell 结构读取/写回
│   ├── structure_edit.py    # 超胞、固定原子、真空层、z 居中
│   ├── config.py            # 配置读取、init、derive、apply、check
│   ├── pao.py               # PAO 三阶段字段、性质模型与最小输入判定
│   ├── input.py             # 可写的 AresInput 对象、模板构造和参数树编辑
│   ├── epc.py               # ARES-EPC 控制输入的 89 键清单和生成
│   ├── kpoints.py           # k 点片段和 line 路径
│   ├── artifacts.py         # 运行上下文、报告和产物发现
│   ├── input_state.py       # 输入计算状态和 PAO 快照有效视图
│   └── postprocess.py       # 输入启用的受支持后处理结果
├── results/
│   ├── __init__.py
│   ├── _common.py           # 结果表的共享表头/数值解析辅助
│   ├── _yaml.py             # ARES-EPC 的 stdlib YAML 子集/frontmatter 解析
│   ├── bands.py             # .eigen.dat / .bands.dat
│   ├── dos.py               # .dos.dat / .pdos.dat
│   ├── optics.py            # .optics.dat
│   ├── pao.py               # ares-pao 文本结果表
│   └── epc.py               # ARES-EPC 文本/YAML 结果
└── plotting/
    ├── __init__.py          # 对外的 plot_* 函数
    ├── _common.py           # 后端、保存、--show、样式等公共行为
    ├── bands.py
    ├── dos.py
    ├── epc.py
    ├── optics.py
    └── pao/                 # PAO 结果按类型绘图
        ├── __init__.py      # 公共 plot_pao_* 导出与分派
        ├── _helpers.py      # 列访问与公共格式化辅助
        ├── optical.py       # 光学/光谱与 PDOS 图
        ├── transport.py     # 输运与参数化曲线图
        └── topology.py      # 投影带与拓扑图
```

`tools/` 不属于运行时包，只放可复现的开发/维护脚本；`tests/fixtures/` 放测试夹具。

## 2. 分层与依赖方向

```text
                ┌──────────────┐
                │ cli          │  参数解析、菜单、退出码映射
                └──────┬───────┘
          ┌────────────┼─────────────┬──────────────┐
          ▼            ▼             ▼              ▼
     ┌─────────┐  ┌─────────┐  ┌──────────┐  ┌──────────┐
     │ ares    │  │ results │  │ plotting │  │ core     │
     │ 输入/运行│  │ 输出解析 │  │ 绘图展示 │  │ 共享基础 │
     └────┬────┘  └────┬────┘  └────┬─────┘  └──────────┘
          └────────────┴────────────┴──────────────┘
                         只向下依赖 core
```

依赖规则（新代码必须遵守）：

1. `core` 是最底层共享基础，只依赖标准库/声明的第三方库，不导入 `ares`、`results`、
   `plotting` 或 `cli`。它包含叶子级数据契约，不包含流程编排。
2. `ares` 是输入/运行域，只依赖 `core`；它不解析结果文件，也不依赖 `plotting`。
3. `results` 是输出数据解析域，只依赖 `core`。它接收已解析的路径，不发现文件、不依赖
   `ares`/`plotting`/`cli`。
4. `plotting` 可以依赖 `core` 和 `results` 的**数据模型**，但不读取原始文件、不解析 ARES
   表格。
5. `cli` 可以依赖以上所有层，但只做参数解析、交互和调用；业务逻辑不能写在 `cli` 中。
6. 任何层都不能反向依赖 `cli`；禁止循环导入。包级 `__init__.py` 不导入会引发 I/O 或重依赖
   （ASE、matplotlib）加载的模块。
7. `run.py` 是跨域的薄门面，可以调用 `ares.artifacts` 和 `results`，只绑定位置和转发现成
   函数；它不实现新的定位/解析规则，其他域模块也不依赖它。
8. 新增依赖前先确认它属于哪一层；当前基础重依赖 ASE 和 matplotlib 仍只在需要它的函数内
   按需导入，不因包导入而承担启动开销。

数据流也按此方向：

```text
配置生成：cli -> ares.vocabulary/config/kpoints/structures -> core.fs
检查/提取：cli -> ares.artifacts -> results.<kind> -> core.export / plotting.<kind>
绘图：    results.<kind> 的数据模型 -> plotting.<kind>
门面：    run.py -> ares.artifacts + results.<kind>
```

## 3. 模块职责与禁止事项

| 源码路径 | 负责 | 不应负责 |
| --- | --- | --- |
| `cli/main.py` | 入口、选择子命令、调用业务函数、异常转退出码、启动交互菜单 | 打开 ARES 数据文件、生成配置内容、做科学计算 |
| `cli/parser.py` | 构造 argparse、注册子命令和选项、绑定 handler | 执行业务逻辑、打开 ARES 数据文件 |
| `cli/options.py` | 共享命令行选项和 PAO 选项元数据 | 维护另一套业务规则 |
| `cli/commands/*.py` | 接收参数、调用域模块、打印或写出结果、映射业务异常 | 拥有解析/绘图/配置算法 |
| `cli/menu/engine.py` | TTY 菜单、状态化表单、导航、命令预览和执行 | 维护另一套业务逻辑、在失败时丢弃表单设置 |
| `cli/menu/state.py` | 菜单会话的草稿状态 | 持久化设置、写业务文件 |
| `cli/menu/tree.py` | 菜单树结构和 `run()` | 实现表单业务动作 |
| `core/errors.py` | 项目异常层级、退出码常量、可操作错误消息的基础 | 依赖具体解析器或 CLI |
| `core/fs.py` | 路径解析、原子写入、备份、输出到 stdout/文件 | 判断 ARES 字段、改写科学数据 |
| `core/schemas.py` | `Dataset`/`ColumnSpec`、数据 schema 版本、列和单位定义 | 读取文件、扩散到 CLI 行为 |
| `core/export.py` | 把 `Dataset` 渲染为 CSV/TSV/JSON/`.dat`，处理表头与行 | 自行解析 ARES 文件、改变物理量 |
| `core/units.py` | Hartree/eV 等单位换算常量 | 决定物理量语义、读写数据文件 |
| `core/toml_render.py` | 生成 TOML 的可读渲染：双层数组多行、内层数组单行 | 解释 ARES 字段、决定配置语义 |
| `ares/vocabulary.py` | ARES 大写/规范小写名称、作用域、枚举编号及其读写转换 | 文件格式解析、配置语法之外的业务 |
| `ares/structures.py` | ares.cell 结构读取/写回和结构模型（含运动标志） | 超胞、固定原子、真空层等几何编辑 |
| `ares/structure_edit.py` | 超胞、固定原子方向组合、真空层、二维材料 z 居中 | 写回格式、配置生成、运行 ARES |
| `ares/config.py` | 配置读取、生成、派生、应用和安全检查 | 完整 ARES 科学输入校验、运行 ARES |
| `ares/pao.py` | PAO 三阶段字段分类、来源模型检查、最小 PAO 输入判定、常用默认值和性质输入合并 | SCF/NSCF 投影、运行 ARES、解析 PAO 结果 |
| `ares/input.py` | 可写的 ARES 输入对象、参数路径、自动建块、模板包装和写出前本地检查 | 新 ARES 名称/枚举、CLI 解析、运行 ARES、完整科学校验 |
| `ares/epc.py` | ARES-EPC 控制输入的键清单、值和生成约束 | 运行 ARES-EPC、读取 EPC 结果或 HDF5、复制逐键科学校验 |
| `ares/input_comments.py` | ARES PAO/ARES-EPC 生成输入的字段注释表 | 生成配置、派生输入或运行外部程序 |
| `ares/kpoints.py` | k 点片段生成、手动/自动 line 路径 | 写完整 `ares.toml`、生成全部中间 k 点 |
| `ares/artifacts.py` | 由配置/报告/outdir 解析运行上下文、定位数据产物 | 读取 `.log` 作为科学数据、各自实现第二套搜索 |
| `ares/input_state.py` | 读取 ARES 输入的计算状态；按 ARES2026 规则合并最小 PAO 输入与其快照 | 结果文件发现、结果解析、绘图、运行 ARES |
| `ares/postprocess.py` | 把输入状态映射到受支持的后处理结果 kind（原生、PAO、ARES-EPC） | 解析结果文件、执行 ARES、复制完整科学校验 |
| `run.py` | `AresRun`/`ResultReader` 位置绑定门面，转发 inspect 和结果读取 | 新的文件名规则、解析/绘图逻辑、缓存或写文件 |
| `results/_common.py` | 结果表文件头、列、数值行的共享解析辅助 | 绑定某一个科研含义的列语义 |
| `results/bands.py` | `.eigen.dat`/`.bands.dat` 解析、筛选和 `Dataset` 转换 | 物理修正、绘图、发现文件 |
| `results/dos.py` | `.dos.dat`/`.pdos.dat` 解析、筛选和转换 | 重算 DOS、物理修正 |
| `results/optics.py` | `.optics.dat` 解析和转换 | 重算介电函数、带内项、平滑 |
| `results/pao.py` | `ares-pao` 文本结果表和 PAO 谱/介电转换 | 读取模型/基组表、重算谱、发现文件 |
| `results/epc.py` | ARES-EPC 文本/YAML 结果、声子谱/DOS/热力学/alpha2F | 读取 HDF5、运行 ARES-EPC、重算物理量 |
| `results/_yaml.py` | ARES-EPC 的受限 YAML/frontmatter 解析 | 通用 YAML 1.2 的全部语法、读非 EPC 配置 |
| `plotting/_common.py` | 后端选择、图尺寸/DPI/标题、保存、`--show` 边界 | 解析数据、改变单位 |
| `plotting/bands.py` 等 | 消费对应数据模型并生成图 | 读取原始 ARES 文件 |
| `plotting/pao/` | 按结果家族（optical/transport/topology）分派并绘制 PAO 文本结果 | 读取原始 ARES 文件、重算科学量 |

## 4. 数据模型归属

| 类型 | 归属 | 说明 |
| --- | --- | --- |
| `Structure` | `ares/structures.py` | 只读结构；不修改源结构 |
| `AresInput` | `ares/input.py` | 可写的 ARES 输入文档；内部保存规范模型，写出时转为 ARES 形式 |
| `EpcInput` | `ares/epc.py` | 有序 ARES-EPC `key = value` 控制输入；支持加载、模板构造、类型化修改、功能默认值和写出 |
| `AresInputState` | `ares/input_state.py` | 一个 ARES 输入的计算类型、prefix/outdir、kpoints、nbnd/nspin、output、pao 和 PAO 快照有效视图；只读 |
| `RunContext`、`Artifact`、`DataSource`、`ResultRoot` | `ares/artifacts.py` | 运行目录、报告/配置解析结果、产物状态、后处理数据源和参数化输出的位置根 |
| `BandData`、`EigenData` | `results/bands.py` | 保留 ARES 自旋编号、1-based k/band 索引和 Ha/eV 单位 |
| `DosData`、`PdosData` | `results/dos.py` | 总 DOS、投影通道和自旋信息 |
| `OpticsData` | `results/optics.py` | 六分量复介电数据、静态值和表头元数据 |
| `PaoTable`、`PaoEpsData` | `results/pao.py` | PAO 文本结果表、PAO 介电谱 |
| `EpcTable`、`PhononSpectrumData`、`PhononDosData`、`PhononThermalData`、`Alpha2fData` | `results/epc.py` | EPC 文本/YAML 结果和绘图层数据模型 |
| `Dataset`、`ColumnSpec` | `core/schemas.py` | 导出层中立表示；不包含物理推断 |
| 异常类型 | `core/errors.py` | 跨层共享；不反向依赖业务层 |

模型规则：

- 科学量字段带单位后缀（如 `_ha`、`_ev`、`_bohr`）；不使用无单位的裸数值字段。
- ARES 的数字枚举编号只存在于 `ares.vocabulary` 边界；内部领域模型使用规范名/内部枚举。
- ARES 原始索引和自旋编号在数据模型中保留语义，不在解析时偷偷改成 0-based 或重排。
- 解析模块产出带版本/元数据的类型化对象；导出层只做表示形式转换，绘图只做展示转换。

## 5. 新功能应该放在哪里

| 新需求 | 放置位置 | 注意 |
| --- | --- | --- |
| 新 ARES 名称、作用域或枚举编号 | `ares/vocabulary.py` | 只追加名称/编号；附来源和测试；其他模块不硬编码 |
| 新 ARES-EPC 控制键或生成约束 | `ares/epc.py` | 附 ARES-EPC 来源；键清单和默认值不散落在 CLI |
| 新配置任务/模板/派生规则 | `ares/config.py` | 不改结构、XC、截断、自旋等科学参数 |
| 新 k 点模式或路径解析 | `ares/kpoints.py` | 输出 `[KPTS]` 片段，使用数字 `KMODE` |
| 新结构格式 | `ares/structures.py` | 新格式若需重依赖，在该模块按需导入 |
| 新结构几何编辑 | `ares/structure_edit.py` | 保留本包 `Structure` 模型；ASE 只做按需几何辅助 |
| 新报告字段/产物类别 | `ares/artifacts.py` + `core/schemas.py` | 不猜文件名；报告缺字段明确失败 |
| 新结果文件类型 | 新增 `results/<kind>.py` | 同步 `core/schemas.py` 的 schema/列、导出适配和 `plotting/<kind>.py` |
| 运行/结果位置门面 | `run.py` | 只转发现有函数；不复制搜索、解析、导出或绘图规则 |
| 新导出格式 | `core/export.py` | 保持 `Dataset` 契约；不改解析器 |
| 新图类型或公共绘图行为 | `plotting/<kind>.py`、`plotting/_common.py` | 只消费已解析数据；默认 `Agg`，`--show` 显式 |
| 新 CLI 子命令 | `cli/parser.py` 的参数注册、`cli/commands/` 的薄 handler；业务放对应域模块 | CLI 不读原始文件、不组装科学字段 |
| 新的可选外部依赖 | 使用它的域模块内惰性导入 | 未安装时返回退出码 6 并给出安装提示 |
| 共享文件/安全操作 | `core/fs.py` | 配置、k 点、导出和绘图共用；不复制逻辑 |
| 维护/同步脚本 | `tools/` | 不进入 wheel，不成为运行时依赖 |
| 测试夹具 | `tests/fixtures/ares_runs/`、`tests/fixtures/structures/` | 记录夹具来源、输入、单位和校验和 |

没有跨越两层的新职责时，不新建顶层模块；不要为了一个函数新建一个仅再导出的文件。

## 6. 新增模块或子包的判定

默认在现有 owner 模块中实现。满足下列**任一**条件时才新建模块：

1. 新功能拥有独立的数据模型、文件格式或公共接口，超过一个内部辅助函数的范围。
2. 两个以上同层模块需要同一职责，且它属于该层而不是某一流程内部。
3. 现有 owner 文件已经承担多个可独立理解的功能，继续加入会让职责混杂或难以测试。
4. 需要替换/扩展一个可选能力（例如新的结构格式或导出后端），且不应污染主路径。

满足下列**任一**条件时，把模块提升为子包：

- 模块内部出现多个稳定子领域（例如 `config` 读取、生成、派生、合并各有独立规则）；
- 单文件超过约 400 行，或需要独立的内部辅助和对外 API；
- 需要保持原有 `from ares_tools.ares.config import ...` 入口稳定，同时拆分实现。

提升为子包时保留 `__init__.py` 的公共入口，只重导出稳定函数；原导入路径不要突然消失
（需要迁移时按项目规范的兼容性流程处理）。

新增模块后必须同步：

- [源码架构](SOURCE_ARCHITECTURE.md) 的树和职责表；
- 受影响的[总体设计](ARES_TOOLS_DESIGN.md)/[软件架构](SOFTWARE_ARCHITECTURE.md)；
- 模块 docstring、相关测试和任务测试记录；
- 如涉及用户可见行为，更新 `docs/guides` 或 `README.md`。

## 7. 导入、公共 API 与实现规则

- 包内跨模块导入使用绝对导入（如 `from ares_tools.core.errors import ...`）；同包私有辅助
  可用相对导入。不要使用通配符导入。
- `src/ares_tools/__init__.py` 只保留 `__version__` 和稳定的包级导出；不要在包初始化时
  执行 I/O、解析配置或导入 ASE/matplotlib。
- `cli` 的 console script 入口固定为 `ares_tools.cli:main`；`main(argv=None) -> int` 可被
  测试直接调用。
- 模块级函数优先接受显式参数、返回显式对象；不要用全局可变状态传递运行上下文。
- 读取/解析函数不写文件，写入函数不重新解析；I/O、格式解析、筛选、导出、绘图分别实现。
- 所有预期的文件/格式/参数错误使用 `core.errors` 的错误并带上下文；不要只在 CLI 里
  临时构造错误字符串。
- 重依赖惰性导入；ASE 只在自动 k 路径分支导入，matplotlib 只在 `plotting` 入口按需选择后端。
- 新代码遵循[代码规范](../guides/CODING_STANDARDS.md)和[项目规范](../guides/PROJECT_STANDARDS.md)。

## 8. 典型扩展流程

### 新增一种结果数据（例如新的谱文件）

1. 在 `results/<kind>.py` 定义数据模型、schema/表头校验、读取和 `to_dataset`。
2. 在 `core/schemas.py` 增加 schema 常量、列和单位定义（如需新的导出列）。
3. 在 `ares/artifacts.py` 增加从报告解析该产物类别的规则（不猜路径）。
4. 在 `plotting/<kind>.py` 只消费该数据模型绘制。
5. 在 `cli/parser.py` 增加/扩展子命令和选项；在 `cli/commands/` 增加/扩展薄分派；业务不写进 CLI。
6. 加入真实 ARES 夹具、单元/CLI/绘图测试，并在任务测试记录中写来源和验收。

### 新增一个 CLI 子命令

1. 先确认业务函数已在对应域模块实现；否则先实现域函数，不在 CLI 写逻辑。
2. 在 `cli/parser.py` 注册参数、帮助、默认值，由 `cli/commands/` 调用一个业务函数。
3. 业务错误由统一层级映射为设计规定的退出码，stderr 带修复提示。
4. 添加非 TTY、stdout 纯净、退出码和 `--json`/`--format` 测试（如适用）。

### 新增 ARES 输入键或枚举

1. 只修改 `ares/vocabulary.py` 的冻结表和来源记录；编号只追加不重排。
2. 确认解析接受大写或规范小写名称、枚举词或数字，写出固定为大写名称+数字枚举。
3. 若涉及配置生成/派生，补 `ares/config.py` 及对应测试；不要在 CLI 或解析器里硬编码。

## 9. 反模式

- 在 `plotting` 中打开 ARES 原始文件，或在 `results` 中查找文件名。
- 在 `cli` 中拼 ARES 配置、解析表格、计算物理量。
- 在多个模块各写一份名称表、枚举编号或 `[KPTS]` 拼写。
- 在 `core` 中编排 ARES 流程或反向导入业务层；在 `ares`/`results` 中导入 `cli`。
- 新建通用的 `utils.py` 或顶层 `common.py` 堆放无归属代码；共享逻辑应进入
  `core` 的明确模块，包内私有辅助命名为 `_common.py`。
- 为了测试暴露生产代码不需要的公共 API。
- 包 `__init__.py` 产生导入副作用、读取文件或强制导入 ASE/matplotlib。
- 把一次性脚本放进 `src/ares_tools/` 或 `tools/` 以外的运行时路径；把受限数据放入夹具。

## 10. 与现有文档的对应

| 文档 | 负责内容 |
| --- | --- |
| [总体设计](ARES_TOOLS_DESIGN.md) | 功能范围、CLI、配置/数据格式和验收要求 |
| [软件架构](SOFTWARE_ARCHITECTURE.md) | 系统分层、关键决策、配置/报告/数据流和外部契约 |
| 本文 | `src/ares_tools` 的精确布局、层间依赖和新增功能的放置规则 |
| [代码规范](../guides/CODING_STANDARDS.md) | Python 风格、类型、错误、I/O 和测试写法 |
| [项目规范](../guides/PROJECT_STANDARDS.md) | 仓库结构、依赖、兼容性、Git 和发布 |
| [路线图](ROADMAP.md) | 里程碑和任务顺序 |
