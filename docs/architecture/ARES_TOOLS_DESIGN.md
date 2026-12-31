# ares-tools / arestools 设计方案

- 状态：已确认（2026-12-24）
- 日期：2026-12-24
- 定位：ARES 的 Python 输入输出与配置工具
- 范围：输入生成、配置生成/修改、结果解析、数据导出、matplotlib 绘图
- 不在范围：DFT 计算、作业提交、PAO 数据解析/执行、WFC/WAVECAR 分析、PAW 增广、EBS、
  跃迁偶极；PAO 输入生成由 `T23`/`T24` 支持

## 1. 命名与安装

固定名称如下：

| 项 | 名称 |
| --- | --- |
| PyPI 分发名 | `ares-tools` |
| Python 导入名 | `ares_tools` |
| 命令行 | `arestools` |
| Python 最低版本 | 3.10+（CI 验证 3.10–3.15） |

安装方式：

```bash
pip install ares-tools
```

发布为纯 Python 包，不提供独立二进制，不做 Rust/PyO3 扩展，不包含或复制 ARES 源码，
不引入 PAO 或 ARES 求解器 crate。

## 2. 目标与非目标

### 2.1 目标

1. 读取 ARES 输入配置，识别任务、结构、赝势、prefix、outdir、k 点和已启用的输出。
2. 生成 ARES 输入配置和 TOML 片段：
   - 从 `ares.cell` 直接生成自包含任务：SCF、relax、vc-relax、md；
   - 基于现有 ARES 输入生成目标任务；固定势任务（NSCF、bands、DOS/PDOS、optics）继续
     基于现有 SCF 输入生成；
   - `[kpoints]`、`[optics]`、`[output]` 等局部片段；
   - 输入生成覆盖除 Wannier 外的全部 ARES 计算任务；PAO 由 T23/T24 独立入口覆盖。
   - ARES-EPC 的独立 `key = value` 控制输入由 `epc input` 生成（T38），当前覆盖
     `dftCode=ares` 的 `phonon`/`elph`/`superconductor`。
3. 生成 k 点配置：
   - `gamma`、`automatic`、`spacing`、`explicit`、`line`；
   - line 模式支持手动路径，以及基于 ASE 的 1D/2D/3D 高对称路径。
4. 读取 ARES 的机器可读报告和文本结果：
   - 任务状态、产物清单、k 点数、带数、自旋；
   - 本征值/能带、DOS/PDOS、光学介电张量；
   - `ares-pao` 文本结果和 ARES-EPC 文本/YAML 结果（T37）。
5. 将结果导出为 CSV/TSV/JSON 和带注释的宽表 `.dat`。
6. 用 matplotlib 绘制能带、DOS/PDOS、光学谱，以及 PAO/EPC 的文本结果图（T37）。
7. 所有功能都提供稳定的非交互命令行接口，供 shell 或 Python 脚本调用。
8. 在交互终端提供可选的编号菜单，但菜单只是命令行的前端。

### 2.2 非目标

第一版明确不做：

- 运行 ARES 计算、提交 Slurm 作业、管理计算队列；
- 解析 WFC/WAVECAR、实空间波函数、EBS、跃迁偶极；
- 读取 `aresbin`、PAW 增广、全电子重构；
- 执行 PAO 计算、读取 PAO 模型/基组数据或 WFC；PAO 输入生成由
  `T23-PAO_PROJECTION` 和 `T24-PAO_PROPERTIES` 支持，`ares-pao` 文本结果后处理由
  T37 支持；
- 读取 ARES-EPC HDF5 或运行 EPC 计算；T37 只处理文本/YAML 结果，T38 只生成控制输入；
- 生成 Wannier 输入（第一版暂不做）；
- 自动识别磁空间群或磁高对称路径；
- 生成 POTCAR、UPF，或自动猜测赝势；
- 解析 `.log` 获取科学数据；
- 复制 ARES 的完整科学输入校验；
- 非线性光学、第一性原理求解或任何新的物理计算。

### 2.3 与同类工具的边界

对齐范围：

- 能带/态密度/光学数据以及 PAO/EPC 文本结果的后处理；
- 输入文件/配置生成；
- 常规 1D/2D/3D 晶体结构的高对称 line 路径生成；不承诺覆盖同类工具的全部分段。

不对齐的范围：

- 同类工具的完整一维/二维/三维编号路径体系；
- WAVECAR 任务 51/282/713/714；
- 磁性/磁空间群路径；
- 作业提交、弹性常数、分子动力学等其它模块。

## 3. 总体结构

```text
ares-tools/
  pyproject.toml
  README.md
  src/
    ares_tools/
      __init__.py
      __main__.py
      run.py           # AresRun/ResultReader 位置绑定薄门面
      cli/
        main.py        # argparse、子命令、错误到退出码
        menu.py        # 可选交互菜单
      core/
        errors.py      # 错误类型与退出码
        fs.py          # 原子写入、备份和 stdout/文件输出
        schemas.py     # 数据契约、schema、列和单位
        export.py      # Dataset 导出为 CSV/TSV/JSON/.dat
      ares/
        vocabulary.py  # ARES 大写名称与枚举编号表
        structures.py  # ares.cell 结构读取
        config.py      # 读取、生成、派生、应用、检查 TOML
        kpoints.py     # k 点片段生成和 line 路径
        artifacts.py   # 报告和产物发现
      results/
        _common.py     # 结果表共享解析辅助
        bands.py       # 能带/本征值解析与导出
        dos.py         # DOS/PDOS 解析与导出
        optics.py      # 光学结果解析与导出
      plotting/
        _common.py     # 后端、保存、--show
        bands.py       # 能带图
        dos.py         # DOS/PDOS 图
        optics.py      # 光学谱图
  tests/
    fixtures/
    test_*.py
  tools/
```

模块边界：

- 源码按 `cli`、`core`、`ares`、`results`、`plotting` 分层；层间依赖只允许向下，具体规则
  见[源码架构与扩展原则](SOURCE_ARCHITECTURE.md)。
- `ares.config` 不负责判断 ARES 的全部物理约束；它负责结构化的读写、任务派生和格式检查。
- `ares.vocabulary` 是 ARES 大写块名/键名、作用域和枚举永久编号的唯一事实源；`ares.config`
  和 `ares.kpoints` 通过它读写 ARES 文本，不自行拼写名称或编号。
- `ares.kpoints` 生成 TOML 片段，不直接写完整 `ares.toml`。
- `ares.artifacts` 统一根据 ARES 报告定位产物；其他模块不各自猜文件名。
- `results.bands`/`results.dos`/`results.optics` 只做读取、筛选和导出，不做物理修正。
- `plotting` 只消费已解析的数据，不解析原始文件。
- `cli` 只做参数解析、交互和错误转退出码；业务逻辑放在各域模块。
- `core` 提供跨层共享的错误、文件安全操作、数据契约和导出，不反向依赖业务层。
- `run.py` 是包级薄门面，绑定运行位置并转发 `inspect` 和结果读取；不新增定位/解析规则，
  也不被其他域模块依赖。

## 4. 命令行设计

### 4.1 入口行为

- 有子命令：严格非交互，不等待任何标准输入。
- 无参数且 stdin/stdout 是 TTY：默认进入菜单；菜单提供编号的业务入口、
  配置初始化状态表单、帮助和版本；非 TTY 仍不进入菜单。
- 无参数且非 TTY：打印帮助并以参数错误退出，不能卡住脚本。
- `--version`：打印 `arestools <version> (ARES report schema <schema>)`。

### 4.2 子命令总览

```text
arestools [--version]

arestools inspect --dir RUN [--config FILE] [--prefix P] [--outdir DIR] [--json]

arestools bands extract --dir RUN [--config FILE] [--prefix P] [--outdir DIR]
                         [--file FILE] [--kind bands|eigen ...]
                         [--spin all|up|down]
                         [--band-range MIN MAX]
                         [--energy-window MIN MAX --energy-unit ha|ev]
                         [--format csv|tsv|dat|json] [-o FILE] [--force]
arestools bands plot    --dir RUN [--config FILE] [--prefix P] [--outdir DIR]
                         [--kind bands|eigen ...]
                         [-o|--output IMAGE] [--force] [--show]

arestools dos extract   --dir RUN [--config FILE] [--prefix P] [--outdir DIR]
                         [--file FILE] [--kind total|pdos ...]
                         [--spin all|up|down] [--format csv|tsv|dat|json] [-o FILE] [--force]
arestools dos plot      --dir RUN [--config FILE] [--prefix P] [--outdir DIR]
                         [--kind total|pdos ...]
                         [--energy-window MIN MAX --energy-unit ha|ev]
                         [-o|--output IMAGE] [--force] [--show]

arestools optics extract --dir RUN [--config FILE] [--prefix P] [--file FILE]
                          [--format csv|tsv|dat|json] [-o FILE]
arestools optics plot    --dir RUN [--config FILE] [--prefix P] [--component all|xx|yy|zz|xy|xz|yz]
                          [--part real|imag|both] [-o IMAGE] [--show]

arestools kpoints generate [--structure FILE]
                            --mode gamma|automatic|spacing|reduced|explicit|line
                            [--grid Nx Ny Nz | --spacing VAL | --generators TEXT | --points FILE]
                            [--shift SX SY SZ]
                            [--path TEXT | --path-file FILE | --auto-path]
                            [--npoints N] [--pbc PX PY PZ]
                            [-o FILE]

arestools config init   --task scf|relax|vc-relax|md
                        [--structure FILE]       # 默认当前 ares.cell
                        --kpoints FILE|gamma|automatic|spacing|reduced|explicit|line
                        [--species LABEL:PSEUDO ...]
                        [--pseudo-dir DIR]       # 默认 .
                        [--nspin {1,2,4}] [--lspinorb]
                        [--starting-magnetization LABEL:VALUE ...]
                        [--spin-angle LABEL:ANGLE1:ANGLE2 ...]
                        [--input-dft VALUE] [--xc-backend {builtin,libxc}]
                        [--vdw-correction RECIPE]
                        [--hubbard SPECIES:ORBITAL:U[:J] ...]
                        [--hubbard-atom ATOM:ORBITAL:U[:J] ...]
                        [--dftu-formulation {dudarev,liechtenstein}]
                        [--dftu-projector {atomic,ortho-atomic}]
                        [--v-pairs FILE]
                        [--ecut VALUE] [--erho VALUE]
                        [--fft-grid N1 N2 N3]
                        [--prefix P] [--outdir DIR]
                        [-o|--output FILE] [--force]

arestools nscf --from SCF.toml
               [--task nscf|bands|dos|pdos|optics]
               [--kpoints FILE_OR_MODE] [--grid NX NY NZ | --spacing VAL |
                --generators TEXT | --points FILE | --path TEXT |
                --path-file FILE | --npoints N | --auto-path | --pbc PX PY PZ]
               [--nbnd N] [--attach-pao] [PAO 直接选项]
               [--optics-file FILE | --optics-omega-max HA
                --optics-npoints N --optics-broadening HA]
               [-o FILE] [--force] [--dry-run]

arestools config apply  --target ares.toml --fragment FILE
                        [--replace] [--dry-run]

arestools config check  ares.toml [--json]
```

> 具体参数字典以实现阶段冻结；命令名和“功能 → 子命令”的映射保持稳定。
> `--kind` 可以重复；结果菜单的数字/范围选择与这些重复参数等价。PAO、EPC 的
> extract/plot 也接受重复 `--kind`，EPC 另有 `--config` 读取控制输入。

### 4.3 通用规则

- `--dir` 解析计算目录；未指定时默认当前目录。运行类命令的输入配置默认为 `<dir>/ares.toml`，
  `--config FILE` 可指定其他文件；报告路径由配置中的 prefix/outdir 解析。
- `--prefix` 覆盖配置中的 prefix；`--outdir` 覆盖配置中的 outdir（如果提供）。
- 数据后处理（`extract`/`plot` 等）的产物定位按第 7.1.1 节的优先级：优先使用输入配置的
  outdir/prefix，手动指定 outdir 搜索时遇到多个不同 prefix 要报错，`--file FILE` 是最后
  的显式兜底；仍按产物的 schema/kind 校验，不绕过格式/版本检查。
- 数据写 stdout 或 `--output -`；诊断、日志写 stderr。
- `--force` 才允许覆盖数据文件或镜像。
- `--dry-run` 只输出计划或 diff，不写文件。
- 所有配置写入先写临时文件，再原子替换。
- 菜单中的每一步都打印等价的命令行；菜单和命令行调用同一个函数。
- 非 TTY 环境绝不要求输入。
- CLI 的帮助、错误、`Hint:` 和菜单文本使用英文；项目设计/文档使用中文，避免非 UTF-8
  输出环境的编码兼容问题。

### 4.4 退出码

| 退出码 | 含义 |
| --- | --- |
| 0 | 成功 |
| 1 | 未分类内部项目错误（程序缺陷；正常输入不应触发） |
| 2 | 参数用法错误 |
| 3 | 配置文件/输入文件错误 |
| 4 | 缺少所需产物，或产物类型/格式不支持 |
| 5 | 写入冲突、权限或 I/O 错误 |
| 6 | 可选依赖未安装（当前保留给未来可选依赖；ASE 和 matplotlib 是基础依赖） |

stderr 必须提供可执行的修复提示；不得只写 “failed”。

## 5. 输入配置生成与修改

所有输入生成入口统一遵守功能默认值规则：当某个任务或功能开关打开时，生成器为该功能补齐
缺失的基础参数；用户显式设置、来源配置值、命令行值和菜单值优先。只使用所属程序公开的
默认值，不伪造 `automatic` 值，也不因为功能关闭而主动写 `false`。ARES 的 `config init`、
PAO 的 `PAO_PROPERTY_DEFAULTS` 和 ARES-EPC 的 `EPC_FEATURE_DEFAULTS`/
`EPC_METHOD_DEFAULTS` 都按此规则实现。
生成的输入同样要有字段注释：ARES TOML 和 ARES-EPC 生成器都使用行内注释；ARES TOML
对齐到第 32 列，ARES-EPC 对齐到第 40 列。ARES-EPC 解析器也接受 `#`/`!` 整行注释。Python 输入 API 默认带字段注释，`comments=False` 可关闭；`render_toml` 保持纯 TOML。注释来自所属程序公开的字段说明，不编造含义；注释表集中在
`ares/input_comments.py`。枚举字段在注释中写出数值码对应的名称。

### 5.1 ARES 名称与枚举输入/数字输出

ARES 输入按表作用域逐层使用块名/键名；大写写法是 ARES 官方推荐写法，小写规范写法也支持
解析。本项目遵守以下约定：

- 解析同时接受 ARES 大写名称（如 `[CTRL]`、`[[SPEC]]`、`[KPTS]`、`CALC`、`POTSRC`、
  `KMODE`）和对应的规范小写名称（如 `[control]`、`[species]`、`[kpoints]`、`calculation`、
  `startingpot`、`mode`）；嵌套表同理。同一表内同一字段不能同时出现大小写两种写法，否则
  报冲突。
- 本软件生成或重写的一律使用大写名称：块名、键名、嵌套表逐层使用 ARES 大写名称。
- 枚举键的值在输入中接受 ARES 枚举词或永久数字编号（如 `CALC = "scf"`/`CALC = 0`、
  `KMODE = "gamma"`/`KMODE = 0`）；解析后统一为内部规范枚举值，生成时只写数字。
- ARES2026 的纯字符串枚举没有数字编号（如 `pao_jdos_smeartype` 的 `gauss`/`lorentz`、
  `pao_linear_response_kind`）；这些字段生成时保留 ARES 枚举词，不能写成数字，否则 ARES
  解析器会拒绝。其余带数字编号的 ARES/PAO 枚举仍一律输出数字。
- 布尔值解析接受 TOML `true`/`false` 或 `1`/`0`，生成一律使用 `true`/`false`；路径、标签和
  前缀保持 TOML 字符串；数组按 ARES 要求。
- ARES 的 `[kpoints] path` 节点数组允许标签字符串与坐标数值混合；读取层必须接受这种 ARES
  写法，不能因通用 TOML 解析器的同质数组限制而拒绝。
- `input_dft` 按特殊选择器规则处理：有数字编码时使用内置/libxc 编号或
  `[exchange, correlation]` 数字对；没有数字编码的值（如 `lda`）使用带引号的 ARES 名称；
  不混用两套编号空间。
- 内部模型使用规范小写名和规范枚举值；规范小写名称也可作为输入，规范枚举值仅用于内部；
  输入枚举值接受 ARES 枚举词或数字。
- 大写名称表、枚举编号表、布尔键和 XC 选择器规则以 ARES 输入规范为上游，在
  `ares/vocabulary.py` 独立维护；本项目不复制 ARES 源码。其他历史拼写不在支持范围。
- 名称必须在所属表作用域有效；枚举编号越界、同表大小写冲突或其他不支持写法必须明确报错。
  未知字段原样保留并报告，不静默丢弃；枚举编号只追加、不重排。

### 5.2 配置读取

`ares/config.py` 读取已有 `ares.toml` 后，至少能识别：

- `[control]` 下的 `calculation`、`structure`、`pseudo_dir`、`prefix`、`outdir`、`startingpot`；
- `[system]` 下的结构相关项、赝势映射、泛函/XC、`nspin`、`nbnd`、占据、截断；
- `[kpoints]`；
- `[optics]`；
- `[output]`。

读取接受 5.1 的大写或规范小写名称、枚举词或数字，内部转为规范小写名和规范枚举值；仅用于
分析和派生，不自动“纠正”用户未明确要求修改的字段。

### 5.3 自包含任务：`config init`

`config init` 从 `ares.cell` 直接生成不依赖先前电子态的自包含任务配置：

| 任务 | `CALC` | 最小配置的含义 |
| --- | --- | --- |
| `scf` | `0` | 自洽基础配置 |
| `relax` | `5` | 固定晶胞离子优化；ARES 默认使用 BFGS |
| `vc-relax` | `6` | 联立优化晶胞和离子；ARES 默认使用 BFGS |
| `md` | `7` | ARES 当前明确拒绝 `md`；本工具仍生成最小输入模板，并在诊断中提示当前 ARES 不能运行 |

固定势任务（NSCF/bands/DOS/PDOS/optics）不在本命令中从结构直接生成，必须通过 5.4 节的
`nscf` 从匹配的 SCF 配置派生，以保持电子态兼容。

必需信息：

- `--task`；
- `--kpoints FILE|MODE`（必须显式提供，不提供默认 Gamma；MODE 可直接搭配采样参数）；
- `--structure` 可选：未给时使用当前目录 `ares.cell`；显式给出 `--outdir` 时从该目录的
  `<prefix>.final.cell` 或 `final.cell` 取最终结构；
- 每个物种的 `--species LABEL:PSEUDO`，省略时默认 `<LABEL>.upf`；
- `--pseudo-dir`，省略时默认 `.`。

规则：

- 结构格式第一版使用 ARES 原生 `ares.cell` 格式；
- `--task` 选择上述自包含任务；按任务写入对应的 `CALC` 编号；
- 默认 `PREFIX` 由结构物种在 cell 中的顺序和原子数拼成 `<标签><个数>` 的连续字符串
  （如 Si 2、O 2 → `Si2O2`）；原子数为 0 的物种跳过；结果为空时必须显式 `--prefix`；
  `--prefix` 可覆盖；
- 默认 `OUTDIR = "out"`（相对输入 TOML 所在目录）；`--outdir` 可覆盖；
- 默认从结构物种标签映射到 `<LABEL>.upf` 并使用当前目录作为赝势目录；不检查文件是否存在，
  也不自动选择其他赝势；如需 `input_dft`、`xc_backend`、`nspin` 等，显式传入或使用 ARES
  默认行为；
- 可选显式设置：`NSPIN=1/2/4`、SOC、初始磁化/角度、XC/hybrid、D3/D3M vdW、DFT+U/V
  和 Hubbard `VPAIRS`；hybrid 自动写 `[SYMMET] SYMM = false`，其他任务写 `SYMM = true`；
  完整字段映射、条件校验和 CLI 语法见 T09 设计；
- 默认输出当前目录 `<task>.toml`，已有文件需 `--force`；`STRUCT`/`PPDIR` 写相对输出 TOML
  的路径；
- 可显式给出 `--ecut`/`--erho`（Ha）和 `--fft-grid N1 N2 N3`；未给出的场值由 ARES 默认值
  和结构/赝势决定，不做“科学最优”猜测；
- 生成的文件包含 `[CTRL]`、`[[SPEC]]`、`[SYS]`、`[SYMMET]`、`[ELEC]`、`[KPTS]`、`[OUT]`，
  需要时包含 `[ADV]`；`relax`/`vc-relax` 增加 `[ION]`，`vc-relax` 增加 `[LATT]`。`[SYS]`
  写 ARES 基础默认字段（`ECUT`/`ERHO`/`NBND`/`OCC`/`SMEAR`/`DEGAUSS`），`SCF`/`relax`/
  `vc-relax` 写 `FORCES`/`STRESS = true`；写任务基础收敛/优化/输出参数（见 T09），其余字段
  由 ARES 默认值决定；块名/键名一律使用大写名称，枚举写数字，`[KPTS]` 来自显式 `--kpoints`
  模式或片段；生成字段带集中维护的英文行尾注释；
- 生成文件必须显式写入 `PREFIX` 和 `OUTDIR`，不依赖 ARES 的缺省值；固定势派生配置继续沿用
  源 SCF 配置中的值；
- `relax`/`vc-relax` 写基础 `IONS`/`CELL` 参数；力/应力开关显式写 `FORCES`/`STRESS = true`；
  其余优化器参数和收敛阈值由 ARES 的任务默认值决定；`md` 必须给出当前 ARES 不支持的可见警告；
- 不对生成的泛函、截止能和收敛参数做“科学最优”承诺。

### 5.4 基于现有配置生成：`nscf`（内部 derive）

公开入口是 `nscf`（T25），从现有 SCF 输入生成 `nscf`、`bands`、`dos`、`pdos`、`optics`
输入。内部 `derive_config`/`build_derived_config` 保留为 `nscf` 与 PAO 的实现细节，也保留
自包含任务的语义测试能力；`config derive` 的 CLI 和菜单入口已删除，不再作为兼容入口。

固定势任务（`nscf`/`bands`/`dos`/`pdos`/`optics`）保持既有设计：

- 源配置 `calculation` 必须为 `scf`；结构、赝势、XC、nspin、cutoff、FFT 网格等源态参数
  不覆盖；
- `control.read_restart`/`read_rho`/`read_wfc` 的显式路径和 PAO 路径按输入文件目录解析；
  写出到其它目录时随输入一起重定位，`auto`/`optional` 字面量不变；
- 目标写 `control.startingpot = "file"`；`[OUT]` 不继承源输出开关，但写自己的任务输出基础；
  `[SYS]`/`[ELEC]`/`[SYMMET]` 缺失字段补齐（symmetry 默认 true，hybrid 默认 false），`optics`
  补 `[OPT]` 默认，固定势目标移除源 `FORCES`/`STRESS`；PAO 目标不写 `[OUT]`；
- k 点可直接生成，也可用片段补充。`nscf` 接受全部模式，`bands` 需要 line 或 explicit
  k 点；`dos`/`pdos`/`optics` 默认复用源 SCF 网格，也可用直接 mode 或片段覆盖；
- `--kpoints` 接受 mode 或片段文件；直接 k 点参数只在 mode 下有效，片段与直接参数不能
  混用。直接 k 点源文件（points/path/auto structure）参与输出覆盖保护；
- `--dry-run` 只预检、不写文件，供菜单确认页显示 warning；
- `--nbnd` 可选，不自动增大；PAO 附加或 PAO 投影/U/V 目标也可用 `--nbnd` 显式设置；
- `optics` 的输出基础不写 `SAVEEIG`；
- 写出时使用 5.1 节的大写名称和数字枚举；源中未知字段原样保留并警告；
- 生成的配置仍需通过 ARES 自身准备流程检查。

`nscf --attach-pao` 和 PAO 三阶段入口的字段规则见 T23/T24；PAO 性质输入只生成独立
`ares-pao` 输入，不再由主程序承担投影后的性质计算。ARES2026 的 standalone 阶段判定由
T27 同步；T41 按 ARES2026 删除 `pao_mode`/`pao_output`，PAO 阶段由入口选择，
`nscf --attach-pao` 只保留 `[PAO]` 表。T43 让 `pao properties` 只写 `[control]`
prefix/outdir、`[pao]` 和 `pao_bands` 需要的 line `[kpoints]`，其余上下文由 `ares-pao`
读取 `<outdir>/<prefix>.input.toml` 快照。

### 5.5 TOML 片段与 `config apply`

`kpoints generate`、`config init`、`nscf` 的输出都是完整文件；`config apply` 用于把片段合并进已有 `ares.toml`。k 点/optics 等片段是补充入口，不是直接生成的前置。

安全规则：

- 默认只允许追加**不存在的顶层 section**（按规范 section 身份判断；`[KPTS]` 与 `[kpoints]`
  视为同一节）；
- 已存在同名 section 时，必须显式 `--replace` 才允许替换；
- 只处理简单的顶层 section，不处理嵌套 table、数组 table、inline table；不能安全处理时明确报错并输出片段，提示手工合并；
- 替换按 section 的文本边界处理，不全量反序列化后重写整个文件，以尽量保留其它行的注释和顺序；
- 修改前备份到 `ares.toml.bak`；已存在时生成不覆盖的编号备份；
- 先写临时文件，成功后原子替换；
- `--dry-run` 只显示将要变化的内容；
- 片段可使用大写或规范小写名称、枚举词或数字；解析后统一按大写名称和数字枚举插入或替换，
  目标文件未触及的 section 保留原文本；
- `toml` 包用于解析和验证，不作为保留注释的全量序列化器；
- 如果未来要求完整保留注释和嵌套结构编辑，再考虑额外引入 `tomlkit`，不作为第一版依赖。

### 5.6 校验边界

`config check` 只做：

- TOML 语法；
- ARES 名称作用域、同表大小写冲突、枚举永久编号和不支持的输入写法；
- 必需 section/key 是否存在；
- 类型和基本取值范围；
- 生成器内部一致性。

不做完整的 ARES 科学校验。完整的源态匹配、赝势、截断、网格、特征值等校验由 ARES 自己完成，例如由用户显式执行 ARES 的准备/检查流程。工具不得为了“检查配置”而暗中依赖求解器或复制 ARES 校验逻辑。

当前不解析 ARES2026 的最小/分层 PAO 输入和输入快照合并；工具继续生成完整输入，完整
输入仍由 ARES2026 接受。

### 5.7 输入生成覆盖矩阵

ARES 当前可用的计算任务中，除 Wannier 和 PAO 外的全部任务都有输入文件生成入口：

| 任务 | 生成入口 | 输入来源 | 约束 |
| --- | --- | --- | --- |
| `scf` | `config init --task scf` | `ares.cell` + 物种映射 | ARES 默认设置；显式覆盖结构/赝势/XC/自旋/cutoff |
| `relax` | `config init --task relax` | `ares.cell` + 物种映射 | ARES 默认离子优化器 |
| `vc-relax` | `config init --task vc-relax` | `ares.cell` + 物种映射 | ARES 默认离子/晶胞优化器；支持 `--cell-dofree` |
| `md` | `config init --task md` | `ares.cell` + 物种映射 | ARES 当前不支持；生成时给出可见警告 |
| `nscf` | `nscf --from SCF --task nscf` | 匹配 SCF 配置 + 直接 k 点或补充片段 | 必须先有 SCF 源态；k 点直接生成优先，片段可选 |
| `bands` | `nscf --from SCF --task bands` | 匹配 SCF 配置 + line/显式 k 点或补充片段 | 必须先有 SCF 源态 |
| `dos` | `nscf --from SCF --task dos` | 匹配 SCF 配置，默认复用源网格 | 必须先有 SCF 源态 |
| `pdos` | `nscf --from SCF --task pdos` | 匹配 SCF 配置，默认复用源网格 | 必须先有 SCF 源态 |
| `optics` | `nscf --from SCF --task optics` | 匹配 SCF 配置 + 直接 optics 参数或补充 `[OPT]` 片段 | 必须先有 SCF 源态；不能写出非法 `SAVEEIG` |
| Wannier | 暂不生成 | — | 第一版明确不支持 |
| PAO | `pao projection` / `pao uv` / `pao properties`（T23/T24）；`nscf --attach-pao` | T23 SCF 来源；T24 可组装模型的输入 | T41 后不写 PAO 模式/输出子目录；T43 后 `properties` 只写 control(prefix/outdir)、pao 和必要的 line kpoints |

自包含任务从 `ares.cell` 直接生成；固定势任务基于现有 SCF 输入生成，不改变既有设计。
因此完整覆盖路径是：先由 `config init` 生成自包含任务并运行源 SCF，再用 `nscf` 生成匹配的
固定势任务。固定势任务不能绕过匹配的 SCF 电子态。

### 5.8 Python 输入对象 API

用户要求用 Python 脚本生成和修改 ARES 输入，不只限于交互菜单模板。新增可写的
`AresInput` 对象，作为现有配置模板和 `ares/vocabulary.py` 之上的薄封装：

- 可从现有文件、`build_init_config`、`build_derived_config` 或
  `build_pao_config` 的结果构造；`from_init`、`from_derived`、`from_pao_properties`
  只构造对象，不直接写文件。
- 参数路径按 ARES 块/键名点号分隔，表数组用 `[index]`；也接受名称和整数组成的序列。
  每一段接受 ARES 官方大写名称或规范小写名称。
- `set` 修改任意当前词表内的参数；中间块不存在时自动创建。表数组不自动补空条目，需要
  先用 `append` 加入条目。列入支持 ARES 枚举词或数字、布尔值或 `1/0`。
- 每次修改后在完整文档上重新规范化，再写出 ARES 大写名称、数字枚举和 `true/false`；
  未知字段从文件读入时原样保留，但写入路径不接受词表外名称。
- 提供 `get`、`remove`、`validate`、`render` 和 `write`。写出前默认做与 `config check`
  相同的本地检查；本地检查不替代 ARES 自身的科学输入检查。`render`/`write` 默认带字段注释，
  传 `comments=False` 可输出纯 TOML；直接写输入的 API 同样支持该参数。
- 新增 `docs/guides/PYTHON_API.md` 作为脚本使用说明；README 提供开发者文档入口。

该能力由 `T26-PYTHON_INPUT_API` 定义，不改变现有 CLI 子命令和 `build_*` 函数的返回
语义。

### 5.9 ARES-EPC 控制输入

ARES-EPC 使用独立的 `key = value` 控制文件，与 ARES TOML 分开。`epc input` 从 ARES
TOML 源生成 `phonon`/`elph` 输入，把 `structFile` 写成源 ARES TOML 相对输出文件所在目录的路径并写
`dftCode = "ares"`；`superconductor` 不读取结构源。生成器写显式设置的键、流程必需键、
按 `calcType` 选择的常用默认配置，以及启用功能/方法的缺失基础默认值，其余键交给
ARES-EPC 默认值；核心参数有专用选项，
其余 88 个当前注册键（ARES-EPC v1.0.0）通过 `--set` 透传。ARES-EPC 的逐键默认值和完整
科学校验仍由 ARES-EPC 自己完成。具体范围、默认值、约束和一级菜单见
[T38-EPC_INPUT](T38_EPC_INPUT.md)，v1.0.0 同步见
[T44-EPC_V1_SYNC](T44_EPC_V1_SYNC.md)。

### 5.10 运行/结果位置门面

结果后处理和 `inspect` 都需要重复传 `directory`/`config`/`prefix`/`outdir`。提供两个薄类
消除重复参数，但不复制现有逻辑：

- `AresRun` 保存一次运行位置，`inspect()`/`inspect_payload()` 转发到
  `inspect_run`/`inspect_payload`，`results` 返回同一位置的 `ResultReader`。
- `ResultReader` 按 `bands`、`dos`、`pdos`、`optics`、PAO/EPC kind 等方法调用现有
  `resolve_data_source` 和 `read_*` 函数；每个方法保留 `file=` 兜底。
- 两个类只保存输入位置，不缓存结果、不写文件、不改变 prefix/outdir 搜索规则。
- 输入侧仍由 `AresInput`/`EpcInput` 负责有状态修改；函数接口继续保留作为底层入口。

## 6. 结构与 k 点

### 6.1 结构输入

第一版使用 ARES 原生 `ares.cell` 格式，完整语法和与 POSCAR 的差异见
[ares.cell 结构格式](../guides/ARES_CELL.md)。要点：

- 标题、单个正缩放值、三行晶格、物种标签、各物种原子数、`Direct`/`Cartesian` 和逐原子坐标；
- 标题行之后允许空行和 `#` 注释；
- 每个原子坐标行可带三个运动标志（`0`/`1` 或 `F`/`T`），省略表示三方向自由；不要求
  `Selective dynamics` 行，为兼容 POSCAR 内容可接受该行，但 `.cell` 写出不添加；
- 运动约束按晶格轴解释；非正交晶胞的部分轴约束仍由 TOML 的 Cartesian `ions.fix` 表达；
- 缩放因子只接受单个正数；POSCAR 兼容路径的负体积缩放和三分量缩放不属于 `ares.cell` 规则；
- 解析后晶格与 Cartesian 坐标内部以 Bohr 保存，同时提供 Å 派生属性；Direct 为分数坐标；
- 结构模型保留逐原子逐轴运动标志（输入省略时为全部自由），供 k 路径生成和配置生成读取。

第一版不支持：

- 自动解析 CIF、Material Studio xsd 等格式；
- 自动生成超胞、表面、异质结构。

结构读取只提供给 k 路径生成和配置生成使用；不改变结构文件。

### 6.2 k 点模式

`kpoints generate` 生成 `[KPTS]` 片段，模式使用 ARES 枚举永久编号：

| 模式 | `KMODE` | 必要输入 | 说明 |
| --- | --- | --- | --- |
| `gamma` | 0 | 无 | 生成 `KMODE = 0` |
| `automatic` | 1 | `--grid`、可选 `--shift` | Monkhorst-Pack 规则网格，`KGRID`/`KSHIFT` |
| `spacing` | 2 | `--spacing`、可选 `--shift` | 按倒空间间距生成规则网格，`KSPACING`/`KSHIFT` |
| `explicit` | 3 | 显式点列表文件/参数 | 写 `KPOINTS = [[kx,ky,kz,w], ...]`；用户自行约化，不自动补点 |
| `line` | 4 | 手动路径或 `--auto-path` | 写 `NKPTS` 和 `KWKPATH`；能带/路径采样 |
| `reduced` | 5 | `--generators`、可选 `--shift` | 写 `KGEN` 3×3 和 `KSHIFT`；生成格点后由 ARES 按对称性约化 |

规则：

- 输出为合法的 TOML 片段；
- 片段可使用大写或规范小写名称、枚举词或数字；输出统一为大写名称和数字枚举；
- 显式 k 点权重必须为正且总和为 1（ARES 的输入校验），工具不自动归一化；若总和不为 1，
  报错并给出手工归一化提示；
- line 路径的 `npoints` 写入 ARES 配置，不在工具内生成全部中间点；
- `reduced` 是 ARES 的 reciprocal generating-lattice mesh，不是把 automatic 网格预先约化为
  `explicit` 点列；工具只写 `KGEN`/`KSHIFT`，不计算 IBZ、权重或约化后的点列表；
- `reduced` 的生成矩阵必须是有限、非奇异的 3×3 矩阵，`shift` 三项有限；不自动替换用户给出的
  生成矩阵；
- 不根据 `use_symmetry` 自动修改用户 k 点列表。

### 6.3 手动 line 路径

```bash
arestools kpoints generate \
  --mode line --npoints 20 \
  --path 'G:0,0,0;X:0.5,0,0;M:0.5,0.5,0' \
  -o kpoints.toml
```

- 标签可省略，只写坐标也可以；
- 路径按相邻节点形成连续段；
- 输出片段形如：

  ```toml
  [KPTS]
  KMODE = 4
  NKPTS = 20
  KWKPATH = [["G", 0.0, 0.0, 0.0], ["X", 0.5, 0.0, 0.0], ["M", 0.5, 0.5, 0.0]]
  ```

- `NKPTS` 是每段的区间数（ARES 语义），至少两个节点且相邻节点不能重合；
- 若用户提供断开的路径，工具必须报错并提示拆分任务，不能偷偷把断点连成新路径；
- 不自动寻找高对称点；
- 适用于 1D/2D/磁性和任意用户自定义路径。

### 6.4 自动 1D/2D/3D line 路径

依赖：

- 使用 ASE 作为自动高对称路径后端；ASE 是基础依赖，不通过 optional extra 安装；
- 本工具不直接 import `spglib`；ASE 的路径识别不依赖本项目导入 `spglib`。

行为：

1. 读取结构，把晶格和原子坐标转换为 ASE 所需的 Å 单位；
2. 用显式 `--pbc X Y Z` 指定周期方向（默认 `1 1 1`；例如 2D 为 `1 1 0`，1D 为 `1 0 0`），
   调用 ASE 的 `Cell.bandpath(pbc=...)`；
3. 取 ASE 返回的路径节点、标签和特殊点；
4. ASE 默认路径若包含逗号分隔的多段，只采用第一段连续路径并向 stderr 打印警告；不拼接
   断点，其余段由用户通过 `--path` 显式提供；
5. 写入 ARES `[KPTS]` 片段（`KMODE = 4`、`NKPTS`、`KWKPATH`）；
6. 非默认 `pbc` 和多段路径选择以 warning 打印；stdout 只输出片段。

限制：

- 支持非磁 1D/2D/3D 晶体结构；磁空间群和磁高对称路径不在范围；
- ASE 基于传入晶胞识别 Bravais 晶格，不做 primitive/standardized cell 转换；超胞路径属于
  传入晶胞的布里渊区，需要原胞路径时由用户提供原胞结构；
- 不承诺和同类工具的 301/302/303 全范围一致；
- 缺少 ASE 或 matplotlib 时不再以退出码 6 表示 optional 依赖缺失；它们是基础安装的一部分。

## 7. 结果检查与数据提取

### 7.1 产物发现

`inspect` 读取 ARES 的机器可读报告 `<outdir>/<prefix>.json`（schema 1）和输入配置
（默认 `<dir>/ares.toml`，可用 `--config` 指定）；数据后处理命令在报告存在时也读取这些
字段：

- 从配置读取 prefix、outdir、calculation、结构、k 点、自旋、`nbnd`；
- 从报告读取 `calculation`、`status`（`running`/`completed`/`failed`/`stopped`）、
  `summary`（收敛性看 `summary.converged`）、`artifacts`、`initial_sampling`/`final_sampling`；
- `inspect` 的产物列表和存在状态以报告的 `artifacts` 列表为准，不扫描目录；
- 报告中的相对产物路径按输入配置所在目录解析；绝对路径保持原样；
- 数据后处理（`extract`/`plot`/`pband`）的产物选择按第 7.1.1 节，不把报告 `artifacts`
  作为唯一来源；`--file` 为最后的显式兜底，仍按该产物 schema 校验；
- `inspect` 在报告缺失、必需字段不完整或 `schema` 不支持时明确报错，不用 `.log` 猜测；
  数据后处理在报告缺失时按第 7.1.1 节继续定位规范产物文件；
- 读取报告时忽略未知的可选字段，但缺少必需字段或遇到不支持的格式版本时失败，不静默给出不完整结果。

### 7.1.1 数据后处理产物定位

`inspect` 仍以报告为中心；`extract`/`plot`/`pband` 等数据后处理按下面顺序定位所需产物：

1. **输入配置优先**：显式 `--config FILE` 或默认 `<dir>/ares.toml` 提供 outdir/prefix。按该
   outdir/prefix 定位；报告存在时优先使用报告 `artifacts` 中的同类产物，报告缺失或未声明
   该产物时，按规范文件名（如 `<prefix>.bands.dat`、`<prefix>.eigen.dat`、
   `<prefix>.bands.proj.dat`、`<prefix>.dos.dat`、`<prefix>.pdos.dat`）在该 outdir 查找
   唯一匹配。
2. **手动指定 outdir/prefix**：`--prefix`/`--outdir` 显式覆盖输入配置的值。只给 `--outdir`
   且配置和命令行都没有可用 prefix 时，按所需产物后缀扫描该目录：如果存在多个不同
   prefix，列出候选并报错，提示用 `--prefix` 重新指定；配置或 `--prefix` 已给出 prefix
   时按该 prefix 定位，不报歧义。
3. **显式文件兜底**：只有前两种方式无法得到所需产物，或用户明确选择覆盖时，才使用
   `--file FILE`；仍按该产物的 kind、schema 和格式校验。

不得用 `.log` 推断科学结果；找不到唯一产物、kind 不匹配或 outdir 中存在多个不同 prefix
的候选时，明确报错。报告与 outdir/prefix 的规范文件名冲突时，优先采用报告声明的路径。

该定位规则对所有结果后处理和绘图命令是长期契约。新增的后处理/绘图命令必须复用同一个
`resolve_data_source` 入口，不得各自实现文件名搜索或 prefix 猜测；菜单表单也必须暴露
相同的 Config/Prefix/Outdir/File 字段。菜单在设置 Config 或 Directory 后自动填入可识别的
prefix；只有目录匹配到多个 prefix 且尚未指定 prefix 时，把 Prefix 字段标成错误色并提示
用户重新指定。

### 7.1.2 输入驱动的后处理选择

结果菜单读取显式 `--config` 或默认 `<dir>/ares.toml`（ARES-EPC 为显式 `--config` 指定的
控制输入），解析计算状态并只列出输入启用的受支持结果：

- ARES 原生结果按 `calculation`、`[output]` 的 save 开关和 `disk_io`；PAO 按 `[pao]` 功能、
  拓扑模式、bands/DOS save 开关和 `pao_bands` 的 line k-points；ARES-EPC 按
  `calcType`/`calcRun`/功能开关/方法；
- 最小 PAO 输入（`[control] prefix/outdir`，无 `structure`/`species`）按 ARES2026 分层规则
  合并 `<outdir>/<prefix>.input.toml` 的 `[output]`/`[kpoints]` 和快照表；快照缺失时使用
  输入自身状态，执行时由 CLI 报告快照错误；
- 工具未支持的结果不列出；输入有效但没有可用结果时阻止提交；`--file` 仍是显式兜底；
- 生成表单从源输入回填可编辑字段，未显示的源设置继续由生成器保留；输入缺失保持原手工
  行为，存在但无效的输入显示错误并保留草稿；
- 结果菜单用编号列出可用 kind；数字选择支持 `1,2`、`1-3`、空格/逗号，也接受 kind 名或
  唯一前缀；有效输入默认全选可用 kind。
- PAO `eps`/`sigma` 光学图可显式指定 y 轴比例 `linear`/`log`/`symlog`（默认 `linear`，
  `symlog` 默认 `linthresh=0.1`）；`log` 要求所选面板数据全为正，`symlog` 用于过零或
  负值数据；非默认比例的主刻度按 `10^x` 标注并带小刻度；菜单提供同名选择器。
- 结果菜单选定 ARES/PAO 输入配置后，若 `Directory` 尚未手动编辑，自动跟到输入解析出的
  outdir；手动编辑过 `Directory` 时保留用户值。EPC 输入不改变 EPC 结果目录。

CLI 的 `--kind` 可重复。多 kind 时 `-o` 是输出目录（省略时写当前目录），每个 kind 一个
文件；图片按 kind 使用默认名，提取按结果族使用 `<prefix>.arestools.<slug>.<format>` 或
`epc_<kind>.<format>`。单 kind 的 stdout/默认文件/默认图片行为保持不变；`--file` 只允许
一个 kind。PAO/EPC 在未给 `--kind` 且存在有效输入时由输入推导；bands/DOS/optics 省略
`--kind` 的既有默认行为不变。

### 7.2 `inspect`

输出内容：

- 计算目录；
- 输入文件、prefix、outdir；
- calculation/status；
- 可用产物及存在状态；
- k 点数、带数、自旋数（如果报告或输入中有）；
- 可选的固定势/收敛告警摘要。

`--json` 输出稳定结构。路径字段均为解析后的绝对路径；`nkpoints`/`nbands`/`nspin` 从报告
`system` 读取，报告没有该信息时为 `null`；报告列出的产物若不存在，仍保留在列表中并写
`exists: false`，`inspect` 本身不因此失败（读取该产物的 `extract` 命令才使用退出码 4）。
例如：

```json
{
  "schema": 1,
  "directory": "/abs/run",
  "config": "/abs/run/ares.toml",
  "report": "/abs/run/work/ares.json",
  "calculation": "bands",
  "status": "completed",
  "converged": true,
  "prefix": "ares",
  "outdir": "/abs/run/work",
  "nkpoints": 40,
  "nbands": 12,
  "nspin": 1,
  "artifacts": [
    {"kind": "bands", "path": "/abs/run/work/ares.bands.dat", "exists": true}
  ]
}
```

字段以 ARES 实际报告和架构定义的 `inspect` schema 1 为准；`status` 不替代
`summary.converged`。

### 7.3 能带/本征值提取

`bands extract` 读取 ARES 能带/本征值产物，按第 7.1.1 节定位：报告存在时优先使用其声明
且实际存在的 `.bands.dat`（schema 1/2），没有可用该产物时使用 `.eigen.dat`（schema 1）；
报告缺失或未声明时按 outdir/prefix 的规范文件名查找。`--file` 是最后的显式兜底，仍按文件
头校验 schema。导出：

- 自旋；
- k 点索引、分数坐标、权重（若有）；
- 能带索引；
- 本征值（Ha 和/或 eV）；
- 占据（若有）。

`.bands.dat` 提供路径坐标和 `# node` 高对称点标签；`.eigen.dat` 提供 k 权重和加权占据。
两者均保留 ARES 的 1-based `k_index`/`band_index` 和数字自旋编号。

支持：

- 按自旋筛选；
- 按能带范围筛选；
- 可选能量窗口筛选。

筛选语义：

- `--spin all|up|down`：`up`/`down` 对应 ARES 数字自旋 1/2；标量 bands schema 1 视为
  spin 1；
- `--band-range MIN MAX`：1-based、闭区间、按 `band_index` 筛选；
- `--energy-window MIN MAX --energy-unit ha|ev`：闭区间，单位必须显式给出，按对应 Ha/eV
  本征值列筛选；
- 默认不过滤；筛选后没有行时明确报输入错误，不输出空数据集。

导出格式：

- 长表 CSV/TSV/JSON；
- `--wide` 宽表 CSV/TSV/JSON 和带注释的 `.dat`；布局、默认命名和自旋拆文件由 T35
  定义。

### 7.4 DOS/PDOS 提取

`dos extract` 读取 ARES `.dos.dat`（schema 1）或 `.pdos.dat`（schema 1）产物：

- `--kind total`：总 DOS；
- `--kind pdos`：PDOS/投影通道；
- 自旋通道；
- 能量网格、DOS 数值、总态/积分态、通道标签（若有）和 Fermi 元数据。

输入文件选择：

- `--kind` 默认 `total`；`total` 只选择 `dos` 产物，`pdos` 只选择 `pdos` 产物；
- 按第 7.1.1 节定位：报告存在时优先采用报告声明，报告缺失时按 outdir/prefix 的规范文件名
  查找；只给 outdir 搜索且有多个不同 prefix 时明确报错；
- `--file` 是最后的显式兜底，相对当前工作目录解析，文件种类必须与 `--kind` 一致；
- 不使用能带/投影能带产物替代 DOS/PDOS。

自旋选择：

- `--spin all|up|down`，默认 `all`；`up`/`down` 对应 ARES 数字自旋 1/2；
- 标量 DOS/PDOS 只允许 `all`；
- 自旋 DOS 的 `up`/`down` 输出能量列和所选上/下 DOS 列，不保留全自旋 total/integrated；
- 自旋 PDOS 的 `up`/`down` 按通道 `s_z` 选择通道，输出能量列、所选通道和所选自旋总 DOS
  列；不保留全自旋 total 和其他自旋列；
- PDOS 中存在无 `s_z` 的通道或没有匹配通道时报输入错误，不静默丢弃。

不自行生成或重算 DOS；只读取 ARES 输出。

### 7.5 光学提取

`optics extract` 读取 ARES `.optics.dat`（schema 1，13 列）：

- 能量（eV）；
- `xx`、`yy`、`zz`、`xy`、`xz`、`yz` 六个复分量；
- 静态零频值（表头中若有）；
- 校验文件头中的 schema、单位、`tensor_order`、`momentum_unit` 和归一化声明；对缺少当前格式
  声明的旧文件明确提示需要从收敛态重算，不隐式降级；如未来提供 legacy 模式必须是显式选择。

不重新计算介电函数，不做 Drude/带内项。

原生光学、`ares-pao` 文本结果和 ARES-EPC 文本/YAML 结果的后处理扩展由
[T37-EXTENDED_POSTPROCESS](T37_EXTENDED_POSTPROCESS.md) 设计：包含 `optics`、
`pao`、`epc` 的提取和绘图边界、输入定位以及推迟项。

### 7.6 导出数据契约

- CSV/TSV 第一行或注释头包含：schema 版本、数据种类、单位、列名、自旋信息（沿用 ARES 的
  数字自旋编号）；
- JSON 顶层至少包含：`schema`、`kind`、`metadata`、`columns`、`rows`；
- JSON `columns` 为 `{"name": ..., "unit": ...}` 对象数组，`rows` 为按列排列的数组；
- CSV/TSV 使用 `# schema=...`、`# kind=...`、`# columns=<JSON>`、`# metadata=<JSON>` 注释
  行，随后是列名行和数据行；数据默认写 stdout，`-o FILE` 写文件，已有文件需显式 `--force`。
  `.dat` 用空格分隔并保留 `#` 注释；宽表省略 `-o` 时按 `<prefix>.arestools.<kind>.dat`
  写文件，双自旋拆成 `.up.dat`/`.down.dat`；
- 保留原始浮点精度，不因绘图或格式化而截断；
- 默认能量单位按 ARES 输出文件保留，同时可在导出参数中要求额外提供 eV/Ha 列；
- ARES 明确写出的 `unavailable` 可选字段映射为 JSON `null`/CSV 空值；意外缺失的必需数值、
  无法识别的格式或行内字段数不一致时报错，不跳过坏行后继续静默输出。

## 8. 绘图

绘图层使用 matplotlib，默认在无显示环境下使用 `Agg` 后端并保存图片。matplotlib 是基础
依赖，只在绘图入口按需导入；解析、提取、配置和 k 点功能仍不依赖绘图导入。

### 8.1 能带图

- 横轴按 k 路径弧长（如果数据包含路径信息，范围从 0 到最大路径坐标）或 k 点索引；
- 高对称点标签来自 `.bands.dat` 的 `# node` 行（或显式输入），不重新计算，并作为横轴
  刻度标签；
- 有 Fermi 值时纵轴使用 `E - E_F`，并在 0 处画参考线；
- 支持自旋向上/向下：能带图在同一坐标轴内按自旋绘制（spin 1 黑色、spin 2 红色）；DOS/PDOS 中自旋向上为正值、向下为负值；
- 支持 PNG/PDF/SVG。

### 8.2 DOS/PDOS 图

- 总 DOS 或投影 DOS；
- 自旋向上/向下；无自旋纵轴从 0 开始，有自旋纵轴以 0 为中心；
- 通道标签来自输入文件；
- 可设置能量窗和竖直 Fermi 参考线。

### 8.3 光学图

- 六个介电分量分别使用独立面板和独立纵轴，不把所有方向画在同一组坐标轴上；
- 实部/虚部：`--part both` 时每个分量的 Re 和 Im 各自使用独立面板和独立纵轴，
  `--part real|imag` 只显示对应部分；
- 可选择一个分量或全部；每个 `(分量, 实/虚部)` 组合是一个面板；
- 横轴为 eV；
- 不进行平滑、缩放或物理修正。

PAO 谱图和 EPC 文本/YAML 图的具体范围见
[T37-EXTENDED_POSTPROCESS](T37_EXTENDED_POSTPROCESS.md)；本节的能带/DOS/光学通用绘图
规则继续适用。

### 8.4 通用要求

- 默认只保存文件，不自动弹窗；
- `--show` 仅在用户明确请求且环境支持时显示；
- 图片路径必须显式或使用明确默认名：`bands plot` 默认 `bands.png`，`dos plot` 默认
  `dos.png`；无后缀补 `.png`，支持 PNG/PDF/SVG；覆盖已有文件需要 `--force`；
- 不把绘图数据静默改写为不同单位；
- matplotlib 只是展示层，不能反过来影响提取数据。
- matplotlib 只在绘图入口按需导入；核心包导入、CLI 帮助、解析和导出不能因为缺少它而失败。
- 所有图使用统一科研风格：白底、四边向内刻度、主/次刻度、衬线字体、无网格、无图例边框，
  保存为 300 dpi；该样式只在绘图函数保存前应用，不修改调用者的全局 matplotlib rcParams。

## 9. 依赖与打包

### 9.1 基础依赖

```text
ase        # >=3.24；自动 1D/2D/3D 高对称 line 路径
matplotlib # >=3.8.4；绘图
numpy      # >=1.26.4
toml       # >=0.10.2
```

标准库：

```text
json, csv, argparse, pathlib, sys, re, math
```

### 9.2 可选组件与开发依赖

当前没有运行时 optional extra。ASE 会带入 SciPy，但 SciPy 不是本项目的直接依赖；`spglib`
不列为直接依赖，也不直接 import。开发依赖为 `pytest`、`ruff`。退出码 6 和
`OptionalDependencyError` 保留给未来可选依赖，不用于 ASE 或 matplotlib。

- 不引入 pandas、pymatgen、Rust/PyO3；
- 如未来要支持 CIF/更多结构格式，再单独评估并增加可选 extra。

### 9.3 打包

- `pyproject.toml` 使用标准构建后端；
- console script：

```toml
[project.scripts]
arestools = "ares_tools.cli:main"
```

- 版本对齐策略：
  - `arestools --version` 输出包版本；
  - 解析 ARES 报告时检查 `<prefix>.json` 的 `schema`（当前为 1）和关键字段；
  - 不支持的格式版本明确报错，不猜测；
  - 版本说明记录支持的 ARES 输入/输出格式范围。

## 10. 错误处理、可靠性与测试

### 10.1 可靠性规则

- 不解析 `.log` 获取科学数据；
- 不自动猜文件路径、伪势、泛函或 k 点；
- 不静默覆盖文件；
- 配置修改有备份和原子替换；
- 数据输出有单位/列头；
- 退出码和 stderr 明确；
- 读取到不支持的格式版本时失败而不是降级猜测；
- 所有自动 line 路径相关警告（`--pbc`、ASE 默认路径的多段选择和第一段选择）必须可见。

### 10.2 测试

第一阶段至少包括：

- 解析器单元测试：能带/本征值、DOS/PDOS、optics、`<prefix>.json`；
- 真实 ARES 小型算例的 golden fixture；
- CLI 集成测试：
  - 非 TTY 不等待输入；
  - `--json`/`--format` 输出；
  - `--output -` 的 stdout 纯净性；
  - 退出码；
- 配置测试：
  - `vocabulary` 的名称作用域、大小写映射、枚举编号和布尔/XC 规则与 ARES 输入规范一致；
  - 生成文件一律使用 ARES 大写名称和数字枚举；解析接受大写和规范小写名称、枚举词或数字，
    但拒绝同表大小写冲突、未知枚举词和其他不支持写法；
  - `config init` 生成 scf/relax/vc-relax/md 最小配置，任务编号映射、cutoff/FFT grid 覆盖
    和 md 警告正确；
  - `config init` 与 `nscf` 合起来覆盖除 Wannier/PAO 外的全部任务；PAO 由
    `T23`/`T24` 入口覆盖；
  - `nscf` 从匹配的 SCF 源生成固定势目标，源态参数不可覆盖；k 点/optics 可直接生成或
    用片段补充；
  - `config apply` 的备份、原子写入、拒绝覆盖和 `--replace`，以及 `[KPTS]`/`[kpoints]`
    大写同名节的处理；
  - 注释/未知 section 处理符合限定范围；
- k 路径测试：
  - 各模式片段输出 ARES 大写名称和数字 `KMODE`；
  - 手动路径；
  - `reduced` 的 `KGEN`/`KSHIFT` 和生成矩阵校验；
  - ASE 的 3D/2D/1D 自动路径、`--pbc` 和多段选择警告；
  - 不通过可选依赖退出码表示 ASE 或 matplotlib 缺失；
- 直接运行绘图 smoke test；基础安装已包含 ASE 和 matplotlib；
- 打包安装测试：`pip install ares-tools`。

不要求测试阶段运行真实 DFT；使用现有 ARES 输出作为 fixture，必要时由维护者提供小型样例。

## 11. 实施顺序

### 阶段 1：最小可用

1. 包骨架、CLI、版本、错误码；
2. ARES 词表（大写名称、作用域和枚举永久编号）及读写转换；
3. `inspect`；
4. 能带/DOS/光学提取与 CSV/JSON；
5. matplotlib 基础绘图；
6. `config init`（SCF/relax/vc-relax/md）与 `nscf`（固定势任务保留 SCF 源约束）；
7. k 点 `gamma`/`automatic`/`explicit`/手动 `line`；
8. ASE 自动 1D/2D/3D line 路径；
9. 配置安全写入与测试。

### 阶段 2：完善

- 更完整的任务特定参数选项和配置校验；
- 更完整的数据筛选和绘图参数；
- 更详细的 `inspect`/schema 兼容；
- 文档和发布流程；

### 阶段 3：后续

- WFC/aresbin/PAW/EBS/TDM 等，如果要做，应作为独立可选组件，不进入当前轻量包核心；
- 磁空间群路径另行设计；
- Python 输入对象 API 由 `T26-PYTHON_INPUT_API` 提供；批处理任务文件按需求决定。
- 原生光学、PAO 文本结果和 ARES-EPC 文本/YAML 结果的后处理由
  `T37-EXTENDED_POSTPROCESS` 提供；R1–R3 已实现，菜单和其余绘图属于 R4。
- ARES-EPC 控制输入生成由 `T38-EPC_INPUT` 提供，入口为 `epc input` 和顶层
  `ARES-EPC input generation` 菜单。

## 12. 待确认项

实现前需要冻结的待确认项统一在
[DESIGN_OPEN_QUESTIONS.md](../open-questions/DESIGN_OPEN_QUESTIONS.md) 中跟踪（OQ-01 至
OQ-07）。每项确认后，应同时更新对应设计章节。
