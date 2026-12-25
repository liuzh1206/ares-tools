# 使用指南

`ares-tools`（命令 `arestools`）处理 ARES 输入/输出文件：生成配置、检查/合并配置、生成 k 点
片段、读取运行报告、提取结果数据和绘图。它不运行 ARES、不提交作业，也不解析 `.log` 获取
科学数据。

## 安装

Python 最低版本为 3.11。基础安装包含 ASE 和 matplotlib：

```bash
python -m pip install ares-tools
```

开发/测试环境：

```bash
python -m pip install -e ".[dev]"
```

## 快速开始

### 查看运行

```bash
arestools inspect --dir RUN
arestools inspect --dir RUN --json
```

`inspect` 读取 `<outdir>/<prefix>.json`（schema 1）和输入配置，报告状态、产物和 k 点/带数；
不存在的产物显示为缺失，不扫描目录猜测。

### 提取与绘图

```bash
arestools bands extract --dir RUN --format csv -o bands.csv
arestools bands plot --dir RUN -o bands.png
arestools dos extract --dir RUN --format json -o dos.json
arestools dos plot --dir RUN --kind pdos -o pdos.png
```

结果默认写 stdout；`-o FILE` 写文件。覆盖已有输出需要 `--force`。图片支持 PNG/PDF/SVG，
无显示环境默认使用 Agg；`--show` 显式显示。

### 交互菜单

在交互终端直接运行 `arestools` 会进入编号菜单。菜单只是
命令行前端：每个动作先打印等价命令，再调用同一个 CLI 入口。

```text
1. SCF/relax input generation
2. NSCF input generation
3. Structure editing
4. Run inspection
5. Bands extraction / plotting
6. DOS/PDOS extraction / plotting
7. Configuration check / apply
8. PAO input generation
9. Help
10. Version
0. Exit
```

`SCF/relax input generation`、`NSCF input generation`、`Structure editing`、Run inspection、
Bands/DOS 的提取和绘图、配置检查和配置合并都使用状态化表单；每个表单的摘要持续显示已设置的
值，命令失败时留在当前表单，保留设置并显示 CLI 错误。命令预览以 `>>>` 开头，错误以
`!!! ERROR` 开头，Hint 缩进为 `HINT`，warning 以 `*** WARNING` 开头；下一次执行会替换上一次的
命令和错误块。交互终端下用基础 ANSI 颜色给整行上色；字段和 `Current settings` 摘要中，必填未设置字段为
红色、用户设置后为绿色、默认字段不染色，用户把默认字段改成显式值后也显示绿色。`NO_COLOR`、
`CLICOLOR=0`、`TERM=dumb` 或非 TTY 时自动关闭颜色；`HINT` 行继承所属错误/警告的颜色。
菜单自身的校验错误也使用 `!!! ERROR`，并在 `HINT` 行给出应进入的菜单编号；文件已存在时也会指出当前表单的输出/覆盖编号；其他 CLI Hint 会尽量指出当前或上一层菜单的编号。`SCF/relax input generation` 的 Output path
与 Overwrite output 是两个独立菜单项，摘要中的 `Overwrite = yes/no` 显示当前状态。所有编号
菜单和摘要区域在 TTY 下都使用固定区域刷新，不做全屏 TUI；非 TTY 仍不会进入菜单。

选择类参数可以直接输入数字，也可以输入唯一前缀（如 `a` 表示 `automatic`）；必须填写的
参数在设置前以红色显示，设置后显示绿色；K-points 等设置后菜单项显示当前模式
（如 `3. K-points (automatic)`）。摘要中的默认值会直接显示并标注 `(default)`，例如
`Structure = ares.cell (default)`。泛函/杂化泛函和 XC backend 等枚举也使用编号列表。

选择项分行显示，用户输入从新的一行 `> ` 开始。所有多步骤表单都显示固定的
`Current settings` 块；`Structure editing` 的结构操作还会持续显示当前结构文件，NSCF/PAO 表单显示对应的 Calculation、PAO 附加或 optics 设置。

SCF/relax、NSCF 和 PAO 输入生成前会显示最终命令并确认；有预检 warning 时默认 `[y/N]`，
无 warning 时默认 `[Y/n]`，warning 不阻止生成。取消后留在当前表单并保留设置。NSCF 的
K-points 直接设置 mode 和参数，片段文件是补充入口；所有生成功能的 fragment 都不再是前置
要求。

菜单输入会立即校验：例如 grid/shift/pbc/FFT 必须恰好三个数，数值范围、文件路径、生成
矩阵和路径文本不合法会拒绝并重试；重新设置时旧提示和旧模式参数会被覆盖。交互终端下超长的
`ERROR`、`WARNING`、`HINT` 会按词换行，续行缩进与消息正文对齐；非 TTY 保持整行原文。

业务命令执行成功（返回码 0）后退出菜单；失败或取消时留在菜单并保留设置。Help/Version
执行后返回菜单。

`Structure editing` 先通过 `Structure file` 选择结构，摘要会一直显示该路径，再选择超胞、
固定原子、真空层或沿 z 居中。每个操作有自己的参数表单；命令失败时留在该操作表单，保留
当前结构文件和参数。

`kpoints` 可在 Init 和 NSCF 表单里直接选择模式和参数，不需要先运行 `kpoints generate`。
`--kpoints FILE` 仍是 Init/NSCF 的补充片段入口。

### Python 导入（import）

包顶层提供一组稳定接口（`__version__` 也在其中）：

```python
from ares_tools import (
    __version__,
    align_z,
    build_derived_config,
    build_init_config,
    check_config,
    fix_atoms,
    inspect_run,
    main,
    read_structure,
    render_structure,
    supercell,
    vacuum,
    write_structure,
)
```

结构编辑示例：

```python
from ares_tools import read_structure, supercell, write_structure

structure = read_structure("ares.cell")
write_structure(supercell(structure, (2, 2, 1)), "super.cell")
```

`write_structure` 默认拒绝覆盖，需要覆盖时传 `force=True`。命令行入口也可以从 Python
调用：

```python
from ares_tools import main

exit_code = main(["inspect", "--dir", "RUN"])
```

`main(argv)` 接收显式参数时不会读取 `sys.argv`，返回退出码，不会直接退出 Python 进程。
`build_init_config` 和 `build_derived_config` 返回内部配置字典，不直接写文件；需要写文件时
可以沿用 `main(["config", ...])` 或 CLI。

### PAO 投影、U/V 求解与性质计算

三块功能分别命名为 `projection`、`uv`、`properties`，使用直接选项设置：

```bash
# 1. PAO 投影：SCF 输入生成投影/模型输入
arestools pao projection --from scf.toml --pao-basis upf --pao-interp \
  -o pao_projection.toml

# 2. PAO U/V 迭代求解：SCF 输入生成 U/V 求解输入
arestools pao uv --from scf.toml --pao-basis upf --pao-interp \
  --pao-acbn0 --pao-eacbn0 --pao-eacbn0-v-cutoff 2.6 -o pao_uv.toml

# 3. PAO 性质计算：读取第 1 步的投影输入，生成 ares-pao 性质输入
arestools pao properties --from pao_projection.toml \
  --pao-hk --pao-dos --pao-dos-grid 4 4 4 \
  --pao-dos-energy -10 2 121 -o pao_properties.toml
```

`properties` 必须读取已有投影输入（`calculation = pao` 且 `[pao] pao_mode = run`），
不会重新做投影；它只生成独立 `ares-pao` 的性质输入，主程序 `ares` 不再承担投影之后的
性质计算。`ares-pao pao_properties.toml` 是独立程序入口。

- `projection` 不允许 U/V 或性质任务字段。
- `uv` 要求 `--pao-acbn0` 或 `--pao-eacbn0`，不允许性质任务字段。
- `properties` 至少需要一个性质任务；它移除投影输入中的组装、U/V、restart、Hubbard-card
  和 sparse 字段。常见任务包括 `--pao-hk`、`--pao-z2pack`、`--pao-bands`、`--pao-dos`、
  `--pao-optics`、`--pao-transport`、`--pao-topology`、`--pao-band-occ`、
  `--pao-effective-mass`、`--pao-density`、`--pao-ipr`、`--pao-kappa`、`--pao-hall`、
  `--pao-mobility`、`--pao-emissivity`、`--pao-conductivity`。
- 常用参数也直接给出，例如 `--pao-dos-grid`、`--pao-dos-energy`、`--pao-dos-delta`、
  `--pao-optics-grid`、`--pao-optics-energy`、`--pao-temperature-k`、`--pao-tau-fs`、
  `--pao-topology-mode`、`--pao-topology-grid`、`--pao-adaptive`、`--pao-fermi-surface`、
  `--pao-doping` 等。
- `properties` 菜单的 `Function parameters` 子菜单按 DOS、光学、输运、拓扑、电导、
  Fermi surface/doping 和任务文件分组设置全部直接参数；未显式设置的选中功能基础参数由
  生成器按 ARES 默认值补入，显式参数优先。
- NSCF 附加 PAO 使用 `arestools nscf --attach-pao` 和直接 PAO 参数；`config derive` 已移除。

### 结构编辑

```bash
arestools structure supercell ares.cell -o super.cell --repeat 2 2 1
arestools structure fix ares.cell -o fixed.cell --atoms 1-3,5 --axes xz
arestools structure vacuum ares.cell -o slab.cell --thickness 15 --axis c
arestools structure align-z ares.cell -o centered.cell
```

- `supercell`：整数倍超胞，保留物种顺序和逐轴运动标志。
- `fix`：1-based 全局原子编号/范围，`--axes` 支持 `x`/`y`/`z` 任意组合；默认 `xyz`。
- `vacuum`：沿指定晶格矢量每侧增加指定 Å 厚度并居中；`--thickness` 是每侧厚度，`--axis`
  可选 `a`/`b`/`c`，默认 `c`。菜单表单默认输出分别为 `supercell.cell`、`fix.cell`、
  `vacuum.cell`、`center.cell`。
- `align-z`：二维材料沿 c 轴居中，不旋转晶格、不改变晶胞。
- 输出默认拒绝覆盖；`--force` 替换输出文件，输出不能是输入结构本身。

### 生成配置

从 `ares.cell` 生成 SCF 配置（k 点必须显式指定，可直接写模式或传片段文件）：

```bash
arestools config init --task scf --kpoints gamma -o ares.toml
arestools config init --task scf \
  --kpoints automatic --grid 4 4 4 \
  -o ares.toml
```

省略 `--structure` 时默认读取当前目录的 `ares.cell`；显式给出 `--outdir` 时从该目录的
`<prefix>.final.cell` 或 `final.cell` 取最终结构，多个候选时需 `--prefix` 或 `--structure` 消歧。
`config init` 不提供默认 k 点；`--kpoints` 可接受 `gamma`/`automatic`/`spacing`/`reduced`/
`explicit`/`line` 模式，也可接受一个 `[KPTS]` 片段文件（片段只是补充入口）。直接模式使用与
`kpoints generate` 相同的采样参数（如 `--grid`、`--path`、`--points`、`--auto-path` 等）。
生成的字段默认带英文行尾注释，注释内容集中维护；可选字段出现时才写对应注释。

常见任务支持 `scf`、`relax`、`vc-relax`、`md`；默认从结构的物种标签生成
`<元素>.upf` 映射，`PPDIR` 默认 `.`；需要其他赝势时用 `--species`/`--pseudo-dir` 覆盖，
工具不检查赝势文件是否存在，也不自动猜测其他文件名。固定势任务（`nscf`/`bands`/`dos`/
`pdos`/`optics`）通过 `nscf` 命令从 SCF 配置生成：

```bash
arestools nscf --from scf.toml --task bands \
  --kpoints line --path "G:0,0,0;X:0.5,0,0" --npoints 20 -o bands.toml

arestools nscf --from scf.toml --task dos -o dos.toml
```

光学输入可用片段或直接 Hartree 参数（与片段互斥）：

```bash
arestools nscf --from scf.toml --task optics \
  --optics-omega-max 1.102479665270 \
  --optics-npoints 600 \
  --optics-broadening 0.004997907816 \
  -o optics.toml
```

`nscf`/`bands` 需要 line 或 explicit k 点：可以直接用 `--kpoints line|explicit` 加
`--path`/`--points` 等参数生成，也可以用 `--kpoints KPTS.toml` 片段（片段是补充入口）。
`dos`/`pdos`/`optics` 默认复用源 SCF 网格，也可用直接 k 点或片段覆盖。`--dry-run` 只预检并
打印 warning，不写目标文件。`--attach-pao` 与直接 PAO 选项仅用于 `--task nscf`。
`config derive` 已移除。

生成的模板默认写入 SCF 收敛阈值/最大步数、relax 的基础离子/晶胞参数和 `[OUT]` 基础控制；
未指定 `--vdw-correction` 时不写 `VDWCORR`。可选自旋、vdW、DFT+U/V 等参数打开时，会同时
写出对应的基础配置。`vc-relax` 可用 `--cell-dofree all|x|y|z|xy|xz|yz|xyz|shape|volume|2dxy`
设置晶格自由度。

### 检查与合并配置

```bash
arestools config check ares.toml
arestools config apply --target ares.toml --fragment update.toml --dry-run
arestools config apply --target ares.toml --fragment update.toml --replace
```

`config apply` 只合并简单顶层 section；默认追加，替换已有 section 需要 `--replace`；有变化时
先生成 `<target>.bak`，已有备份则递增编号，不覆盖旧备份。

### 生成 k 点

```bash
arestools kpoints generate --mode automatic --grid 4 4 4 \
  -o kpoints.toml

arestools kpoints generate --mode reduced \
  --generators "0,0.125,0.125;0.125,0,0.125;0.125,0.125,0" \
  -o reduced.toml

arestools kpoints generate --mode line --npoints 20 \
  --auto-path --structure structure.cell --pbc 1 1 0 \
  -o kpoints.toml
```

模式：

- `gamma`：Gamma-only；
- `automatic`：规则网格 `KGRID`/`KSHIFT`；
- `spacing`：按倒空间间距 `KSPACING`；
- `reduced`：ARES 生成格点 `KGEN`/`KSHIFT`，由 ARES 运行时按对称性约化；
- `explicit`：显式权重点文件；
- `line`：手动 `--path`/`--path-file` 或 ASE `--auto-path`。

手动路径示例：

```bash
arestools kpoints generate --mode line --npoints 20 \
  --path 'G:0,0,0;X:0.5,0,0;M:0.5,0.5,0' \
  -o kpoints.toml
```

自动路径使用 ASE 的默认高对称路径：读取 `ares.cell` 的晶格后构造 ASE `Cell`，调用
`Cell.bandpath(pbc=...)`，再取默认路径的第一个高对称段。PBC 是 periodic boundary conditions，
三个数分别对应晶格矢量 a/b/c：`1` 表示该方向周期重复，`0` 表示该方向隔离；至少一个方向必须为
`1`，默认 `1 1 1`。例如：

- 3D 晶体：`--pbc 1 1 1`
- 2D 片层（c 轴为真空）：`--pbc 1 1 0`
- 1D 链：`--pbc 1 0 0`

菜单路径是 `SCF/relax input generation` → `K-points` → mode `line` → Path source `auto`，随后会
询问 PBC 并显示 `a, b periodic; c isolated` 这样的摘要。ASE 默认路径有多段时只采用第一段并
打印 warning；其他段用 `--path` 手动提供，工具不会拼接断点。

## 输入/输出约定

- ARES TOML 接受大写名称和规范小写名称，枚举可写 ARES 枚举词或数字；生成片段统一用大写
  名称和数字枚举。
- 结果文件按声明的 schema 解析；缺少必需字段/列、坏行、错误列数或不支持 schema 时明确失败。
- 数据输出写 stdout 或文件；诊断和 warning 写 stderr。
- 非 TTY 环境不等待输入；交互菜单只在 TTY 中使用。
- 配置写入使用备份和原子替换；没有全局用户配置文件，也不隐式读取 `HOME` 下的配置。

## 当前范围限制

- ARES 原生光学提取和光学绘图按用户要求暂缓；PAO 投影/ACBN0、性质计算和独立
  `ares-pao` 输入生成已支持；
  Wannier 输入生成不在范围。
- 不运行 ARES、不做作业提交、不解析 `.log`、不重构 PAW/WFC/PAW 数据。
- 当前已发布版本为 `0.2.0`；后续版本提升和发布决策由发布任务决定。
- 支持的 Python 为 3.11、3.12、3.13；CI 在 Ubuntu 上验证。

更多兼容与变更规则见 [发布与兼容说明](RELEASE_AND_COMPATIBILITY.md)。
