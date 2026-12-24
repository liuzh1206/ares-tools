# ares-tools / arestools 设计方案

- 状态：已确认（2026-12-24）
- 日期：2026-12-24
- 定位：ARES 的 Python 输入输出与配置工具
- 范围：输入生成、配置生成/修改、结果解析、数据导出、可选 matplotlib 绘图
- 不在范围：DFT 计算、作业提交、PAO、WFC/WAVECAR 分析、PAW 增广、EBS、跃迁偶极

## 1. 命名与安装

固定名称如下：

| 项 | 名称 |
| --- | --- |
| PyPI 分发名 | `ares-tools` |
| Python 导入名 | `ares_tools` |
| 命令行 | `arestools` |
| Python 最低版本 | 建议 3.9+（实现前以 CI 环境确认） |

安装方式：

```bash
pip install ares-tools
# 需要绘图时
pip install "ares-tools[plot]"
# 需要自动 3D 高对称 line 路径时
pip install "ares-tools[kpath]"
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
   - 输入生成覆盖除 Wannier 和 PAO 外的全部 ARES 计算任务。
3. 生成 k 点配置：
   - `gamma`、`automatic`、`spacing`、`explicit`、`line`；
   - line 模式支持手动路径，以及基于结构的三维高对称路径。
4. 读取 ARES 的机器可读报告和文本结果：
   - 任务状态、产物清单、k 点数、带数、自旋；
   - 本征值/能带、DOS/PDOS、光学介电张量。
5. 将结果导出为 CSV/TSV/JSON。
6. 在安装 `plot` extra 时用 matplotlib 绘制能带、DOS/PDOS、光学谱。
7. 所有功能都提供稳定的非交互命令行接口，供 shell 或 Python 脚本调用。
8. 在交互终端提供可选的 VASPKIT 风格编号菜单，但菜单只是命令行的前端。

### 2.2 非目标

第一版明确不做：

- 运行 ARES 计算、提交 Slurm 作业、管理计算队列；
- 解析 WFC/WAVECAR、实空间波函数、EBS、跃迁偶极；
- 读取 `aresbin`、PAW 增广、全电子重构；
- 处理 PAO；
- 生成 Wannier 或 PAO 的输入（第一版暂不做）；
- 自动生成任意一维/二维结构的高对称路径；
- 自动识别磁空间群或磁高对称路径；
- 生成 POTCAR、UPF，或自动猜测赝势；
- 解析 `.log` 获取科学数据；
- 复制 ARES 的完整科学输入校验；
- 非线性光学、第一性原理求解或任何新的物理计算。

### 2.3 与 VASPKIT 的关系

对齐范围：

- 能带/态密度/光学数据的后处理；
- 输入文件/配置生成；
- 常规三维块体结构的高对称 line 路径生成。

不对齐的范围：

- VASPKIT 的完整一维/二维/三维 301/302/303 路径体系；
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
      cli/
        main.py        # argparse、子命令、错误到退出码
        menu.py        # 可选交互菜单
      core/
        errors.py      # 错误类型与退出码
        fs.py          # 原子写入、备份和 stdout/文件输出
        schemas.py     # 数据契约、schema、列和单位
        export.py      # Dataset 导出为 CSV/TSV/JSON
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

## 4. 命令行设计

### 4.1 入口行为

- 有子命令：严格非交互，不等待任何标准输入。
- 无参数且 stdin/stdout 是 TTY：默认进入菜单，无需 `--menu`；第一版最小菜单提供帮助、版本和
  退出，后续任务增加业务菜单项。
- 无参数且非 TTY：打印帮助并以参数错误退出，不能卡住脚本。
- `--menu`：显式进入菜单。
- `--version`：打印 `arestools <version> (ARES report schema <schema>)`。

### 4.2 子命令总览

```text
arestools [--menu] [--version]

arestools inspect --dir RUN [--config FILE] [--prefix P] [--outdir DIR] [--json]

arestools bands extract --dir RUN [--config FILE] [--prefix P] [--outdir DIR]
                         [--file FILE]
                         [--spin all|up|down]
                         [--band-range MIN MAX]
                         [--energy-window MIN MAX --energy-unit ha|ev]
                         [--format csv|tsv|json] [-o FILE] [--force]
arestools bands plot    --dir RUN [--config FILE] [--prefix P] [--outdir DIR]
                         [-o|--output IMAGE] [--force] [--show]

arestools dos extract   --dir RUN [--config FILE] [--prefix P] [--outdir DIR]
                         [--file FILE] [--kind total|pdos]
                         [--spin all|up|down] [--format csv|tsv|json] [-o FILE] [--force]
arestools dos plot      --dir RUN [--config FILE] [--prefix P] [--outdir DIR]
                         [--kind total|pdos]
                         [--energy-window MIN MAX --energy-unit ha|ev]
                         [-o|--output IMAGE] [--force] [--show]

arestools optics extract --dir RUN [--config FILE] [--prefix P] [--file FILE]
                          [--format csv|tsv|json] [-o FILE]
arestools optics plot    --dir RUN [--config FILE] [--prefix P] [--component all|xx|yy|zz|xy|xz|yz]
                          [--part real|imag|both] [-o IMAGE] [--show]

arestools kpoints generate [--dir RUN] [--structure FILE]
                            --mode gamma|automatic|spacing|explicit|line
                            [--grid Nx Ny Nz | --spacing VAL | --points FILE]
                            [--shift SX SY SZ]
                            [--path TEXT | --path-file FILE | --auto-path]
                            [--npoints N] [--symprec VAL]
                            [-o FILE]

arestools config init   --task scf|relax|vc-relax|md
                        --structure FILE
                        --species LABEL:PSEUDO [--species ...]
                        --pseudo-dir DIR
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

arestools config derive [--from SOURCE_TOML]
                        --task scf|relax|vc-relax|md|nscf|bands|dos|pdos|optics
                        [--structure FILE]
                        [--species LABEL:PSEUDO ...] [--pseudo-dir DIR]
                        [--input-dft VALUE] [--xc-backend backend]
                        [--nspin N] [--ecut VALUE] [--erho VALUE]
                        [--fft-grid N1 N2 N3]
                        [--kpoints FILE] [--nbnd N]
                        [--optics-file FILE] [-o FILE] [--force]

arestools config apply  --target ares.toml --fragment FILE
                        [--replace] [--dry-run]

arestools config check  ares.toml [--json]
```

> 具体参数字典以实现阶段冻结；命令名和“功能 → 子命令”的映射保持稳定。

### 4.3 通用规则

- `--dir` 解析计算目录；未指定时默认当前目录。运行类命令的输入配置默认为 `<dir>/ares.toml`，
  `--config FILE` 可指定其他文件；报告路径由配置中的 prefix/outdir 解析。
- `--prefix` 覆盖配置中的 prefix；`--outdir` 覆盖配置中的 outdir（如果提供）。
- 各 `extract` 子命令的 `--file FILE` 可显式指定一个产物；仍按该产物的 schema 校验，不绕过
  格式/版本检查。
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
| 6 | 可选依赖未安装（例如未安装 `matplotlib` 却请求绘图，或未安装 `seekpath` 却请求自动 line 路径） |

stderr 必须提供可执行的修复提示；不得只写 “failed”。

## 5. 输入配置生成与修改

### 5.1 ARES 大写输入与数字枚举

ARES 输入按表作用域逐层使用块名/键名；大写写法是 ARES 官方推荐写法，小写规范写法也支持
解析。本项目遵守以下约定：

- 解析同时接受 ARES 大写名称（如 `[CTRL]`、`[[SPEC]]`、`[KPTS]`、`CALC`、`POTSRC`、
  `KMODE`）和对应的规范小写名称（如 `[control]`、`[species]`、`[kpoints]`、`calculation`、
  `startingpot`、`mode`）；嵌套表同理。同一表内同一字段不能同时出现大小写两种写法，否则
  报冲突。
- 本软件生成或重写的一律使用大写名称：块名、键名、嵌套表逐层使用 ARES 大写名称。
- 枚举键的值一律使用 ARES 永久数字编号（如 `CALC = 2`、`POTSRC = 2`、`KMODE = 4`）；输入
  只接受数字，输出只写数字；不接受也不写枚举文字写法。
- 布尔值解析接受 TOML `true`/`false` 或 `1`/`0`，生成一律使用 `true`/`false`；路径、标签和
  前缀保持 TOML 字符串；数组按 ARES 要求。
- ARES 的 `[kpoints] path` 节点数组允许标签字符串与坐标数值混合；读取层必须接受这种 ARES
  写法，不能因通用 TOML 解析器的同质数组限制而拒绝。
- `input_dft` 按特殊选择器规则处理：有数字编码时使用内置/libxc 编号或
  `[exchange, correlation]` 数字对；没有数字编码的值（如 `lda`）使用带引号的 ARES 名称；
  不混用两套编号空间。
- 内部模型使用规范小写名和规范枚举值；规范小写名称也可作为输入，规范枚举值仅用于内部，
  输入枚举值只接受数字。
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

读取接受 5.1 的大写或规范小写名称和数字枚举，内部转为规范小写名和规范枚举值；仅用于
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
`config derive` 从匹配的 SCF 配置派生，以保持电子态兼容。

必需信息：

- `--structure`；
- 每个物种的 `--species LABEL:PSEUDO`；
- `--pseudo-dir`。

规则：

- 结构格式第一版使用 ARES 原生 `ares.cell` 格式；
- `--task` 选择上述自包含任务；按任务写入对应的 `CALC` 编号；
- 默认 `PREFIX` 由结构物种在 cell 中的顺序和原子数拼成 `<标签><个数>` 的连续字符串
  （如 Si 2、O 2 → `Si2O2`）；原子数为 0 的物种跳过；结果为空时必须显式 `--prefix`；
  `--prefix` 可覆盖；
- 默认 `OUTDIR = "out"`（相对输入 TOML 所在目录）；`--outdir` 可覆盖；
- 不自动选择赝势；如需 `input_dft`、`xc_backend`、`nspin` 等，显式传入或使用 ARES 默认行为；
- 可选显式设置：`NSPIN=1/2/4`、SOC、初始磁化/角度、XC/hybrid、D3/D3M vdW、DFT+U/V
  和 Hubbard `VPAIRS`；hybrid 自动写 `[SYMMET] SYMM = false`；完整字段映射、条件校验和
  CLI 语法见 T09 设计；
- 默认输出当前目录 `ares.toml`，已有文件需 `--force`；`STRUCT`/`PPDIR` 写相对输出 TOML
  的路径；
- 可显式给出 `--ecut`/`--erho`（Ha）和 `--fft-grid N1 N2 N3`；未给出的场值由 ARES 默认值
  和结构/赝势决定，不做“科学最优”猜测；
- 生成的文件包含完整的最小 `[CTRL]`、`[[SPEC]]`、`[SYS]`、`[KPTS]`、`[OUT]`，需要时
  包含 `[ADV]`/`[SYMMET]`，其余字段由 ARES 默认值决定；块名/键名一律使用大写名称，枚举写
  数字，`[KPTS]` 默认 `KMODE = 0`（Gamma），空 `[OUT]` 采用 ARES 的任务输出默认值；
- 生成文件必须显式写入 `PREFIX` 和 `OUTDIR`，不依赖 ARES 的缺省值；固定势派生配置继续沿用
  源 SCF 配置中的值；
- `relax`/`vc-relax` 的任务优化器、力/应力开关和收敛阈值由 ARES 的任务默认值处理；
  本工具不凭空写入科学参数；`md` 必须给出当前 ARES 不支持的可见警告；
- 不对生成的泛函、截止能和收敛参数做“科学最优”承诺。

### 5.4 基于现有配置生成：`config derive`

`config derive` 从现有 ARES 输入生成目标任务配置，目标覆盖 `scf`、`relax`、`vc-relax`、
`md`、`nscf`、`bands`、`dos`、`pdos`、`optics`（Wannier/PAO 除外）。默认逐项复制源配置，
只改任务字段和显式覆盖项。源配置的 `calculation` 不再全局限定为 `scf`。

任务分两类：

| 类别 | 目标任务 | 源和参数规则 |
| --- | --- | --- |
| 自包含任务 | `scf`/`relax`/`vc-relax`/`md` | 源配置可以是任意 ARES 输入；允许通过显式选项覆盖结构、赝势映射、XC、nspin、cutoff、FFT 网格等源参数；`md` 目标给出当前 ARES 不支持的警告 |
| 固定势任务 | `nscf`/`bands`/`dos`/`pdos`/`optics` | **保持既有设计**：基于现有 SCF 输入生成；源配置 `calculation` 必须为 `scf`，结构、赝势、XC、nspin、cutoff、FFT 网格等源态参数不覆盖 |

执行步骤：

1. 读取 `--from` 源配置；
   - `--from` 省略时依次查找当前目录 `scf.toml`、`ares.toml`；
   - 输出未给 `-o` 时默认 `<task>.toml`，覆盖需 `--force`；
2. 默认复制源字段；只改任务相关字段：
   - `[CTRL]` 的 `CALC`（目标任务的枚举编号）；
   - 固定势目标的 `[CTRL]` `POTSRC = 2`（file）；自包含目标不强制该设置；
   - `[KPTS]`（如果提供片段）；
   - `[OPT]`（optics 任务）；
   - `[OUT]` 不继承源配置的显式输出开关，产物由 ARES 的任务输出策略默认值决定；
   - `[SYS]` 的 `NBND`（如果显式 `--nbnd`）；
3. 对自包含目标允许显式覆盖：
   - 结构与赝势映射：`--structure`、`--species`、`--pseudo-dir`；
   - XC：`--input-dft`、`--xc-backend`；
   - 电子参数：`--nspin`、`--ecut`、`--erho`、`--fft-grid`；
   - 重新校验结构、物种映射和基本数值范围；
4. 对固定势目标，源态参数覆盖选项直接报错并提示先生成/运行新的 SCF；任务级
   `--kpoints`、`--nbnd`、`--optics-file` 仍按既有规则处理；
5. 输出新的 TOML 文件，不覆盖源文件。

固定势任务的以下约束保持既有设计，仅适用于固定势目标，不再是 `config derive` 的全局限制：

- 源配置的 `calculation` 必须是 `scf`；
- 不改变结构文件、赝势映射、XC、nspin、cutoff、grid 等源态参数。

其余约束：

- 不自动增大 `nbnd`；当 `nbnd` 未显式给出且任务需要空带时，打印“空带请检查”的警告；
- `bands` / `nscf` 若没有提供 line/显式 k 点片段，必须报错，不能默认沿用 SCF 自动网格；
- `optics` 任务不能写出 `SAVEEIG = true`；源配置中的显式输出开关不继承到派生配置；
- `dos`/`pdos`/`optics` 默认复用源 SCF k 网格；用户可用 `--kpoints` 覆盖；
- 写出时一律使用 5.1 节的大写名称和数字枚举；源中未知字段原样保留并警告；
- 生成的配置仍需通过 ARES 自身准备流程检查。

### 5.5 TOML 片段与 `config apply`

`kpoints generate`、`config init/derive` 的输出都是完整文件；`config apply` 用于把片段合并进已有 `ares.toml`。

安全规则：

- 默认只允许追加**不存在的顶层 section**（按规范 section 身份判断；`[KPTS]` 与 `[kpoints]`
  视为同一节）；
- 已存在同名 section 时，必须显式 `--replace` 才允许替换；
- 只处理简单的顶层 section，不处理嵌套 table、数组 table、inline table；不能安全处理时明确报错并输出片段，提示手工合并；
- 替换按 section 的文本边界处理，不全量反序列化后重写整个文件，以尽量保留其它行的注释和顺序；
- 修改前备份到 `ares.toml.bak`；已存在时生成不覆盖的编号备份；
- 先写临时文件，成功后原子替换；
- `--dry-run` 只显示将要变化的内容；
- 片段可使用大写或规范小写名称和数字枚举；解析后统一按大写名称和数字枚举插入或替换，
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

### 5.7 输入生成覆盖矩阵

ARES 当前可用的计算任务中，除 Wannier 和 PAO 外的全部任务都有输入文件生成入口：

| 任务 | 生成入口 | 输入来源 | 约束 |
| --- | --- | --- | --- |
| `scf` | `config init --task scf`；也可 `config derive --from SOURCE --task scf` | `ares.cell` + 物种映射；或现有 ARES 输入 | 自包含目标允许覆盖源参数 |
| `relax` | `config init --task relax`；也可 `config derive --from SOURCE --task relax` | `ares.cell` + 物种映射；或现有 ARES 输入 | ARES 默认离子优化器；自包含目标允许覆盖源参数 |
| `vc-relax` | `config init --task vc-relax`；也可 `config derive --from SOURCE --task vc-relax` | `ares.cell` + 物种映射；或现有 ARES 输入 | ARES 默认离子/晶胞优化器；自包含目标允许覆盖源参数 |
| `md` | `config init --task md`；也可 `config derive --from SOURCE --task md` | `ares.cell` + 物种映射；或现有 ARES 输入 | ARES 当前不支持；生成时给出可见警告 |
| `nscf` | `config derive --from SCF --task nscf` | 匹配 SCF 配置 + k 点片段 | 必须先有 SCF 源态；不能从结构直接生成 |
| `bands` | `config derive --from SCF --task bands` | 匹配 SCF 配置 + line/显式 k 点 | 必须先有 SCF 源态；不能从结构直接生成 |
| `dos` | `config derive --from SCF --task dos` | 匹配 SCF 配置，默认复用源网格 | 必须先有 SCF 源态 |
| `pdos` | `config derive --from SCF --task pdos` | 匹配 SCF 配置，默认复用源网格 | 必须先有 SCF 源态 |
| `optics` | `config derive --from SCF --task optics` | 匹配 SCF 配置 + `[OPT]` 片段 | 必须先有 SCF 源态；不能写出非法 `SAVEEIG` |
| Wannier | 暂不生成 | — | 第一版明确不支持 |
| PAO | 暂不生成 | — | 第一版明确不支持 |

自包含任务可从 `ares.cell` 直接生成，也可从任意现有输入生成；固定势任务继续基于现有
SCF 输入生成，不改变既有设计。因此完整覆盖路径是：先由 `config init` 生成自包含任务并运行
源 SCF，再用 `config derive` 基于现有 SCF 输入生成匹配的固定势任务。固定势任务不能绕过
匹配的 SCF 电子态。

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

规则：

- 输出为合法的 TOML 片段；
- 片段可使用大写或规范小写名称和数字枚举；输出统一为大写名称和数字枚举；
- 显式 k 点权重必须为正且总和为 1（ARES 的输入校验），工具不自动归一化；若总和不为 1，
  报错并给出手工归一化提示；
- line 路径的 `npoints` 写入 ARES 配置，不在工具内生成全部中间点；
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

### 6.4 自动三维 line 路径

依赖：

- 必需时安装 `seekpath`（`pip install "ares-tools[kpath]"`）；
- `seekpath` 会依赖 `spglib`；本工具不直接 import `spglib`，也不直接把 `spglib` 作为顶层依赖；
- `seekpath` 负责对称性识别和标准路径，`spglib` 是它的内部依赖。

行为：

1. 读取结构，构造 `(cell, positions, numbers)`；
2. 调用 seekpath 的原始晶胞路径接口（优先使用 `get_path_orig_cell` 或对应的 explicit 接口）；
3. 使用 `symprec`（默认 `1e-5`）控制对称性容差；
4. 取标准路径的节点和标签；
5. 写入 ARES `[KPTS]` 片段（`KMODE = 4`、`NKPTS`、`KWKPATH`）；
6. 打印使用的 `symprec`、标准化/原胞信息以及任何不可忽略的警告。

限制：

- 只支持三维晶体结构的自动路径；
- 1D/2D 结构自动路径不在第一版范围；二维/一维用户应使用 `--path` 手动路径；
- 不支持磁空间群路径；`seekpath` 只能基于非磁晶体结构；
- 如果输入是超胞，seekpath 可能返回关联原胞的路径；如果该路径不是超胞布里渊区的高对称路径，必须明确警告，不能静默当成超胞路径；
- 如果 seekpath 返回不连续路径段，第一版不得把它们自动拼成连续 line 路径；应报错，要求用户提供手动路径或拆分为多次计算；
- 未安装 `seekpath` 且请求 `--auto-path` 时，返回退出码 6 并提示安装命令；
- 不承诺和 VASPKIT 的 301/302/303 全范围一致；三维 bulk 的高对称路径是主要对齐范围。

## 7. 结果检查与数据提取

### 7.1 产物发现

`inspect` 和 `extract` 读取 ARES 的机器可读报告 `<outdir>/<prefix>.json`（schema 1）和输入
配置（默认 `<dir>/ares.toml`，可用 `--config` 指定）：

- 从配置读取 prefix、outdir、calculation、结构、k 点、自旋、`nbnd`；
- 从报告读取 `calculation`、`status`（`running`/`completed`/`failed`/`stopped`）、
  `summary`（收敛性看 `summary.converged`）、`artifacts`、`initial_sampling`/`final_sampling`；
- 产物路径以报告的 `artifacts` 列表和解析后的配置为准，不靠猜文件名或扫描目录；
- 报告中的相对产物路径按输入配置所在目录解析；绝对路径保持原样；
- 如果报告没有列出某个产物而用户显式提供 `--file`，可使用显式文件，但仍按该产物 schema 校验；
- 报告缺失、必需字段不完整或 `schema` 不支持时明确报错，不用 `.log` 猜测；
- 读取报告时忽略未知的可选字段，但缺少必需字段或遇到不支持的格式版本时失败，不静默给出不完整结果。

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

`bands extract` 读取 ARES 能带/本征值产物，默认优先使用报告声明且实际存在的 `.bands.dat`
（schema 1/2），没有可用该产物时使用声明且存在的 `.eigen.dat`（schema 1）；`--file` 可
显式覆盖，但仍按文件头校验 schema。导出：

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

- CSV/TSV；
- JSON。

### 7.4 DOS/PDOS 提取

`dos extract` 读取 ARES `.dos.dat`（schema 1）或 `.pdos.dat`（schema 1）产物：

- `--kind total`：总 DOS；
- `--kind pdos`：PDOS/投影通道；
- 自旋通道；
- 能量网格、DOS 数值、总态/积分态、通道标签（若有）和 Fermi 元数据。

输入文件选择：

- `--kind` 默认 `total`；`total` 只选择报告中的 `dos` 产物，`pdos` 只选择 `pdos` 产物；
- `--file` 显式覆盖选择，相对当前工作目录解析，文件种类必须与 `--kind` 一致；
- 不扫描目录，不使用能带/投影能带产物替代。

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

### 7.6 导出数据契约

- CSV/TSV 第一行或注释头包含：schema 版本、数据种类、单位、列名、自旋信息（沿用 ARES 的
  数字自旋编号）；
- JSON 顶层至少包含：`schema`、`kind`、`metadata`、`columns`、`rows`；
- JSON `columns` 为 `{"name": ..., "unit": ...}` 对象数组，`rows` 为按列排列的数组；
- CSV/TSV 使用 `# schema=...`、`# kind=...`、`# columns=<JSON>`、`# metadata=<JSON>` 注释
  行，随后是列名行和数据行；数据默认写 stdout，`-o FILE` 写文件，已有文件需显式 `--force`；
- 保留原始浮点精度，不因绘图或格式化而截断；
- 默认能量单位按 ARES 输出文件保留，同时可在导出参数中要求额外提供 eV/Ha 列；
- ARES 明确写出的 `unavailable` 可选字段映射为 JSON `null`/CSV 空值；意外缺失的必需数值、
  无法识别的格式或行内字段数不一致时报错，不跳过坏行后继续静默输出。

## 8. 绘图

绘图层使用 matplotlib，默认在无显示环境下使用 `Agg` 后端并保存图片。matplotlib 是
`plot` extra 的可选依赖；未安装时绘图命令必须报可选依赖错误、返回退出码 6，并在错误提示中
给出安装命令 `python -m pip install "ares-tools[plot]"`；解析、提取、配置和 k 点功能不受影响。

### 8.1 能带图

- 横轴按 k 路径弧长（如果数据包含路径信息）或 k 点索引；
- 高对称点标签来自 `.bands.dat` 的 `# node` 行（或显式输入），不重新用 seekpath 计算；
- 可在有 Fermi 值时画参考线；
- 支持自旋向上/向下分别绘制；
- 支持 PNG/PDF/SVG。

### 8.2 DOS/PDOS 图

- 总 DOS 或投影 DOS；
- 自旋向上/向下；
- 通道标签来自输入文件；
- 可设置能量窗和 Fermi 参考线。

### 8.3 光学图

- 六个介电分量；
- 实部/虚部；
- 可选择一个分量或全部；
- 横轴为 eV；
- 不进行平滑、缩放或物理修正。

### 8.4 通用要求

- 默认只保存文件，不自动弹窗；
- `--show` 仅在用户明确请求且环境支持时显示；
- 图片路径必须显式或使用明确默认名：`bands plot` 默认 `bands.png`，`dos plot` 默认
  `dos.png`；无后缀补 `.png`，支持 PNG/PDF/SVG；覆盖已有文件需要 `--force`；
- 不把绘图数据静默改写为不同单位；
- matplotlib 只是展示层，不能反过来影响提取数据。
- matplotlib 只在绘图入口按需导入；核心包导入、CLI 帮助、解析和导出不能因为缺少它而失败。

## 9. 依赖与打包

### 9.1 基础依赖

```text
numpy
toml
```

标准库：

```text
json, csv, argparse, pathlib, sys, re, math
```

### 9.2 可选依赖

```text
matplotlib  # extra: plot，能带/DOS/光学绘图
seekpath   # extra: kpath，自动 3D line 路径
```

说明：

- `seekpath` 依赖 `spglib`，但 `spglib` 不列为 `arestools` 的直接依赖，也不直接 import；
- `matplotlib` 只通过 `plot` extra 安装，未安装时绘图命令退出 6，其余输入输出功能仍可用；
- 未安装 `seekpath` 时，手动 `--path` 和其余输入输出功能仍可用；
- 不引入 pandas、pymatgen、ASE、Rust/PyO3；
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
- 所有自动 line 路径相关警告（晶胞标准化、超胞、路径断裂）必须可见。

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
  - 生成文件一律使用 ARES 大写名称和数字枚举；解析接受大写和规范小写名称，但拒绝枚举
    文字写法、同表大小写冲突和其他不支持写法；
  - `config init` 生成 scf/relax/vc-relax/md 最小配置，任务编号映射、cutoff/FFT grid 覆盖
    和 md 警告正确；
  - `config init` 与 `config derive` 合起来覆盖除 Wannier/PAO 外的全部任务；
  - `config derive` 可从任意源生成自包含目标并显式覆盖源参数；固定势目标仍要求 SCF 源且
    源态参数匹配；
  - `config apply` 的备份、原子写入、拒绝覆盖和 `--replace`，以及 `[KPTS]`/`[kpoints]`
    大写同名节的处理；
  - 注释/未知 section 处理符合限定范围；
- k 路径测试：
  - 各模式片段输出 ARES 大写名称和数字 `KMODE`；
  - 手动路径；
  - 三维 bulk 的 seekpath 路径；
  - 超胞/对称性警告；
  - 缺少 `seekpath` 时的退出码；
  - 1D/2D 不自动生成路径；
- 安装 `plot` extra 时运行绘图 smoke test；未安装时确认绘图命令返回退出码 6 且核心测试
  通过；
- 打包安装测试：`pip install ares-tools`、`[plot]` extra 与 `[kpath]` extra。

不要求测试阶段运行真实 DFT；使用现有 ARES 输出作为 fixture，必要时由维护者提供小型样例。

## 11. 实施顺序

### 阶段 1：最小可用

1. 包骨架、CLI、版本、错误码；
2. ARES 词表（大写名称、作用域和枚举永久编号）及读写转换；
3. `inspect`；
4. 能带/DOS/光学提取与 CSV/JSON；
5. 可选 `[plot]`：matplotlib 基础绘图；
6. `config init`（SCF/relax/vc-relax/md）与 `config derive`（任意目标任务，固定势任务保留
   SCF 源约束）；
7. k 点 `gamma`/`automatic`/`explicit`/手动 `line`；
8. 可选 `[kpath]`：三维 bulk `seekpath` 自动 line 路径；
9. 配置安全写入与测试。

### 阶段 2：完善

- 更完整的任务特定参数选项和配置校验；
- 更完整的数据筛选和绘图参数；
- 更详细的 `inspect`/schema 兼容；
- 文档和发布流程；
- 1D/2D 自动路径如确有需求，作为独立扩展评估。

### 阶段 3：后续

- WFC/aresbin/PAW/EBS/TDM 等，如果要做，应作为独立可选组件，不进入当前轻量包核心；
- 磁空间群路径另行设计；
- 批处理任务文件或 Python API 稳定化按需求决定。

## 12. 待确认项

实现前需要冻结的待确认项统一在
[DESIGN_OPEN_QUESTIONS.md](../open-questions/DESIGN_OPEN_QUESTIONS.md) 中跟踪（OQ-01 至
OQ-07）。每项确认后，应同时更新对应设计章节。
