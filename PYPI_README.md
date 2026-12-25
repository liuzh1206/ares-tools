# ares-tools

[![PyPI](https://img.shields.io/pypi/v/ares-tools)](https://pypi.org/project/ares-tools/)
[![Python](https://img.shields.io/pypi/pyversions/ares-tools)](https://pypi.org/project/ares-tools/)
[![CI](https://img.shields.io/github/actions/workflow/status/liuzh1206/ares-tools/ci.yml?branch=main)](https://github.com/liuzh1206/ares-tools/actions/workflows/ci.yml)
[![License](https://img.shields.io/github/license/liuzh1206/ares-tools)](https://github.com/liuzh1206/ares-tools/blob/main/LICENSE)

[PyPI](https://pypi.org/project/ares-tools/) · [GitHub](https://github.com/liuzh1206/ares-tools) ·
[使用指南](https://github.com/liuzh1206/ares-tools/blob/main/docs/guides/USAGE.md) · [开发者文档](https://github.com/liuzh1206/ares-tools/blob/main/DEVELOPMENT.md) ·
[问题反馈](https://github.com/liuzh1206/ares-tools/issues)

`ares-tools` 是 ARES 的输入/输出工具。它可以生成和检查 `ares.toml`，生成 k 点，读写
`ares.cell`，生成 ARES-EPC 控制输入，检查运行目录，提取能带和 DOS/PDOS，也能画能带和 DOS 图。

## 安装

需要 Python 3.11 或更高版本。安装时会一并装上 `numpy`、`toml`、`ase` 和 `matplotlib`。

```bash
python -m pip install ares-tools
```

## 使用

### 命令行

常用命令：

```bash
# 检查运行目录
arestools inspect --dir RUN

# 从 ares.cell 生成 SCF 输入
arestools config init --task scf --kpoints automatic --grid 4 4 4 -o scf.toml

# 从已有 SCF 输入生成固定势任务输入
arestools nscf --from scf.toml --task bands \
  --kpoints line --path "G:0,0,0;X:0.5,0,0" --npoints 20 -o bands.toml

# 从 ARES 输入生成 ARES-EPC 控制输入
arestools epc input --from scf.toml --calc-type elph \
  --qmesh 2 2 2 --kmesh 4 4 4 -o elph.in

# 从 SCF 源结构自动找高对称 k 路径
arestools nscf --from scf.toml --task bands \
  --kpoints line --auto-path --npoints 20 -o bands.toml

# 编辑结构
arestools structure vacuum ares.cell -o slab.cell --thickness 15 --axis c

# 生成 k 点
arestools kpoints generate --mode automatic --grid 4 4 4 -o kpoints.toml

# 提取结果
arestools bands extract --dir RUN --format csv -o bands.csv
arestools bands extract --dir RUN --wide --format dat
arestools dos plot --dir RUN -o dos.png
arestools optics extract --dir RUN --format csv -o optics.csv
arestools optics plot --dir RUN -o optics.png
arestools pao extract --dir RUN --kind eps --format csv -o pao_eps.csv
arestools pao plot --dir RUN --kind eps -o pao_eps.png
arestools epc extract --dir RUN --kind alpha2f --format csv -o alpha2f.csv
arestools epc plot --dir RUN --kind alpha2f -o alpha2f.png
```

二维材料通常把 c 轴留作真空方向。line 路径的 PBC（periodic boundary conditions，周期边界条件）是 a/b/c
三个晶格方向的周期开关：`1` 表示周期，`0` 表示隔离（默认 `1 1 1`）。常见写法：

- 3D 晶体：`--pbc 1 1 1`
- 2D 片层（c 轴为真空）：`--pbc 1 1 0`
- 1D 链：`--pbc 1 0 0`

例如：

```bash
arestools kpoints generate --mode line --npoints 20 \
  --auto-path --structure slab.cell --pbc 1 1 0 -o kpoints.toml
```

自动路径会根据 `ares.cell` 和 `--pbc` 生成默认高对称路径；有多段时只采用第一段并给出
warning，其余段用 `--path` 手动提供。

结果默认输出到 stdout；`-o FILE` 写文件，覆盖已有文件要加 `--force`。`--format dat`
省略 `-o` 时，会按 `<prefix>.arestools.<kind>.dat` 写文件；双自旋会拆成 `.up.dat` 和
`.down.dat`。完整参数和其他示例见 [使用指南](https://github.com/liuzh1206/ares-tools/blob/main/docs/guides/USAGE.md)。

数据和绘图的输入默认按输入配置的 outdir/prefix 定位；报告缺失或没有声明该产物时，按
规范文件名查找。只给 `--outdir` 且没有指定 prefix 时，如果目录里有多个不同 prefix，
会报错并要求用 `--prefix` 指定；`--file FILE` 是最后的显式兜底。

### 交互菜单

在交互终端运行：

```bash
arestools
```

会看到编号菜单：

```text
1. SCF/relax input generation
2. NSCF / PAO input generation
3. ARES-EPC input generation
4. Structure editing
5. Run inspection
6. Bands extraction / plotting
7. DOS/PDOS extraction / plotting
8. PAO results extraction / plotting
9. Optics extraction / plotting
10. ARES-EPC results
11. Configuration check / apply
12. Help
13. Version
0. Exit
```

结构编辑、运行检查、能带/DOS 提取和绘图、配置检查/合并都使用同样的编号表单。
`8. PAO results extraction / plotting` 在 DOS 处理下面；PAO 输入生成在
`2. NSCF / PAO input generation` 菜单里，直接选择 projection、U/V 或 properties。`9. Optics` 与
Bands/DOS 并列，按输入配置的 outdir/prefix 定位结果。`3. ARES-EPC input generation` 从
ARES TOML 源生成 ARES-EPC 控制输入；`10. ARES-EPC results` 目前提供 ARES-EPC 文本/YAML
结果的提取与绘图表单。

Bands/DOS 的提取和绘图表单里有 Config、Prefix、Outdir 和 File。设置 Config 或 Directory
后，菜单会自动识别唯一的 prefix。目录里有多个 prefix 且还没有指定时，Prefix 字段会显示
红色 error，提醒你重新设置。

先输入编号选择功能。表单里的字段也有编号；输入编号即可设置或修改。`0` 返回上一层，
`q` 退出。表单顶部的 `Current settings` 显示已设置的值，默认值带 `(default)`；没填的
必填项显示红色，填好后变绿。需要留意的值会显示为 warning 黄色。选项可以输入数字，
也可以输入唯一前缀（例如 `a` 代表 `automatic`）。

生成输入时，菜单会先显示对应的 `arestools` 命令，有 warning 也会一起显示。确认后才写文件：
有 warning 时默认不继续，输入 `y` 才会继续；没有 warning 时直接回车即可。生成成功后退出
菜单；如果命令失败，会留在当前表单，已经填好的内容不会丢，改完可以重新提交。

**生成 SCF 输入**

1. 选 `1. SCF/relax input generation`。
2. 按编号设置 `Task`、`Structure / output directory`、`K-points`；需要时再改
   `Advanced settings` 和 `Output path`。
3. 选 `Generate input file and exit`，检查命令后确认。
4. 输入文件写到 `Output path` 指定的位置。

**生成 NSCF/bands/DOS 输入**

1. 选 `2. NSCF / PAO input generation`。
2. 在 `Calculation` 里选 `nscf`、`bands`、`dos`、`pdos` 或 `optics`，设置
   `Source SCF input`。
3. 选定 Source SCF 后，菜单会从源配置读入 `K-points` 和 `NBND`。自动读到的值保持默认
   颜色，手动修改后才变绿。
4. `bands` 的 K 点需要单独确认。选定 SCF 后，`K-points` 先显示 warning 黄色；设成
   `line` 或 `explicit` 后才变绿。其他任务默认复用 SCF 网格，也可以直接修改。
5. 需要时设置 `NBND`；选 `nscf` 时可以加 PAO，选 optics 时再设置光学参数。
6. 选 `Create input` 并确认。

菜单里不显示的结构、赝势、XC、nspin、cutoff 和 FFT grid 等参数，仍会从 Source SCF
保留下来，并在生成输入时写成大写。

PAO 输入在 `2. NSCF / PAO input generation` 里直接选择 `2. Generate PAO projection input`、
`3. Generate PAO U/V solve input` 或 `4. Generate PAO properties input`：先做 projection，
再用投影文件做 properties；properties 的 `Function parameters` 可以设置各功能的参数。
完整字段说明见 [使用指南](https://github.com/liuzh1206/ares-tools/blob/main/docs/guides/USAGE.md)。PAO 结果提取/绘图是第 7 项
`PAO results extraction / plotting`。

### PAO 投影、U/V 求解与性质计算

```bash
# 1. 投影：SCF 输入 -> PAO 投影输入
arestools pao projection --from scf.toml --pao-basis upf --pao-interp \
  -o pao_projection.toml

# 2. U/V 迭代求解：SCF 输入 -> U/V 求解输入
arestools pao uv --from scf.toml --pao-basis upf --pao-interp \
  --pao-acbn0 --pao-eacbn0 --pao-eacbn0-v-cutoff 2.6 -o pao_uv.toml

# 3. 性质计算：读取投影输入 -> ares-pao 性质输入
arestools pao properties --from pao_projection.toml \
  --pao-hk --pao-dos --pao-dos-grid 4 4 4 -o pao_properties.toml
```

`projection`、`uv`、`properties` 分别对应投影、U/V 迭代求解和性质计算；PAO 参数通过
命令行选项给出。`properties` 菜单的 `Function parameters` 可以设置 DOS、光学、输运、拓扑、
电导和掺杂等参数；选中功能里没设置的参数会按 ARES 默认值写入输入文件。`properties` 必须
读取已有 `calculation = pao`、`pao_mode = run` 的投影输入，只生成独立 `ares-pao` 的性质
输入；投影之后的性质计算交给 `ares-pao`。可以直接指定 `--pao-hk`、`--pao-dos`、
`--pao-optics`、`--pao-transport`、`--pao-bands`、`--pao-topology` 等任务，以及
`--pao-dos-grid`、`--pao-dos-energy`、`--pao-optics-grid` 等参数。

### ARES-EPC 控制输入

```bash
# 1. phonon 预处理：默认 calcRun = preprocess
arestools epc input --from scf.toml --calc-type phonon \
  --qmesh 2 2 2 -o phonon.in

# 2. phonon 后处理：打开热力学和 DOS，自动补基础参数
arestools epc input --from scf.toml --calc-type phonon \
  --calc-run postprocess --qmesh 2 2 2 \
  --set calcPhononThermal=true --set calcPhononDos=true -o phonon_post.in

# 3. elph 后处理：打开 lambda/alpha2F
arestools epc input --from scf.toml --calc-type elph \
  --calc-run postprocess --qmesh 2 2 2 --kmesh 4 4 4 \
  --set calcElphLambda=true --set calcElphAlpha2F=true -o elph.in

# 4. 超导输入不需要结构源
arestools epc input --calc-type superconductor --calc-method Eliashberg \
  --set scAlpha2FFile=elph_alpha2f.dat \
  --set scLambdaTotalFile=elph_total_lambda.yaml -o superconduct.in
```

`phonon`/`elph` 的 `--from` 是 ARES TOML 源，生成的 `structFile` 指向该源的绝对路径；
`superconductor` 不需要源。`calcRun` 默认是 `preprocess`，后处理要显式传
`--calc-run postprocess`。`--set` 可以设置 ARES-EPC 的注册键；启用功能开关时，缺失的
基础参数会按 ARES-EPC 默认值补齐。生成的输入带整行字段注释。

生成后要单独修改某个 EPC 参数，可以用 Python API 读取已有输入再写回：

```python
from ares_tools import EpcInput

cfg = EpcInput.load("elph.in")
cfg.set("calcRun", "postprocess")
cfg.set("dispAmplitude", 0.02)
cfg.set("calcElphLambda", True)  # 打开功能并补齐相关基础参数
cfg.write("elph.in", force=True)
```

也可以重新生成时用 `--set KEY=VALUE` 覆盖单个键；`EpcInput.write` 默认拒绝覆盖已有文件，
`force=True` 才替换。`EpcInput.load` 也兼容 ARES-EPC 原生的无引号标量、无方括号数组和
整行注释。完整键表和 API 见 [Python 输入 API](https://github.com/liuzh1206/ares-tools/blob/main/docs/guides/PYTHON_API.md) 与
[使用指南](https://github.com/liuzh1206/ares-tools/blob/main/docs/guides/USAGE.md)。

### Python 脚本

用 `AresInput` 可以生成、修改 ARES 输入。模板里没有的块会在设置参数时自动创建，写出时
统一使用 ARES 大写名称、数字枚举和布尔值：

```python
from ares_tools import AresInput

cfg = AresInput.from_init(
    task="scf",
    structure_path="ares.cell",
    output_path="scf.toml",
    kpoints_fragment={"mode": "gamma"},
    prefix="si",
)
cfg.set("SYS.ECUT", 60.0)
cfg.set("SYS.DIPOLE.AXIS", "z")
cfg.set("CTRL.STATS.TIMING", "detailed")
cfg.write("ares.toml", force=True)
```

也可以读取已有输入，或用 `from_derived`、`from_pao_properties` 从固定势和 PAO 性质模板
继续修改。完整 API、参数路径和示例见 [Python 输入 API](https://github.com/liuzh1206/ares-tools/blob/main/docs/guides/PYTHON_API.md)。

## 功能

- `inspect`：读取 ARES 运行报告和输入配置，检查任务状态、产物、k 点和带数。
- `config init`、`config check`、`config apply`：生成、检查和合并 ARES 输入。
  `vc-relax` 支持 `--cell-dofree`。
- `nscf`：从 SCF 生成 `nscf`/`bands`/`dos`/`pdos`/`optics` 输入；k 点和 optics 都可直接
  生成，片段文件是补充入口；`nscf` 支持附加 PAO。
- `pao projection`、`pao uv`、`pao properties`：分别生成 PAO 投影、U/V 迭代求解和
  `ares-pao` 性质计算输入；投影/U/V 补常用投影和 ACBN0/eACBN0 默认参数，`properties`
  读取投影输入，菜单支持按功能设置参数并补入 ARES 默认值。
- `pao extract`、`pao plot`：提取和绘制 `ares-pao` 文本结果；`plot` 覆盖 23 个注册类型，
  另支持输入配置驱动的 `cond_*`/`linresp.*`；`(T, mu)` 网格默认热图，可用 `--column`、
  `--temperature`、`--mu` 选择列或切片。
- `epc extract`、`epc plot`：提取 ARES-EPC 文本和 YAML 结果；声子谱、DOS、热力学和
  alpha2F 可以先画图。
- `epc input`：从 ARES TOML 源生成 ARES-EPC `phonon`/`elph` 控制输入；`superconductor`
  不需要结构源。核心参数直接设置，其余注册键用 `--set`。从 EPC 输入生成 ARES
  超胞/位移输入属于 ARES-EPC preprocess，不在本工具内；`structFile` 写绝对路径，
  默认 `calcType` 为 `phonon`；功能开关的缺失基础参数按 ARES-EPC 默认值补齐。
- `structure`：扩胞、固定原子、加真空层（默认 c 轴，可用 `--axis` 选 a/b/c）、二维材料沿 z
  居中，并写回 `ares.cell`。菜单表单默认输出分别为 `supercell.cell`、`fix.cell`、
  `vacuum.cell`、`center.cell`。
- `kpoints generate`：支持 `gamma`、`automatic`、`spacing`、`reduced`、`explicit`、`line`，
  以及 ASE 自动路径。
- `bands`、`dos` 子命令：提取能带、总 DOS 和 PDOS，导出 CSV/TSV/JSON、宽表或 `.dat`，
  也可绘图。`.dat` 宽表可带注释，默认按 prefix 命名；双自旋会拆成两个文件。
- `optics` 子命令：提取原生 ARES `.optics.dat`，导出 CSV/TSV/JSON/`.dat`，或画六个介电分量。
- `pao`、`epc` 的提取命令也支持 `--format dat`（Origin 友好的空格分隔宽表）。
- 交互菜单：常用操作都在编号菜单里。
- Python 脚本：`AresInput` 和 `EpcInput` 可读取/生成模板、修改参数并写出。
- 结果导出支持 CSV、TSV、JSON 和 `.dat`；图片支持 PNG、PDF、SVG。
- Python API 的 `EpcInput` 支持读取/模板生成、修改参数和写出 ARES-EPC 控制输入。
- 生成的 ARES/PAO/EPC 输入文件带字段注释；EPC 使用 ARES-EPC 兼容的整行注释，枚举字段
  在注释中说明数值码含义。

这个包只处理输入、配置和结果文件；ARES 本身由外部程序运行。原生 ARES 光学、
`ares-pao` 文本结果、ARES-EPC 文本/YAML 后处理以及 ARES-EPC 控制输入生成已经支持。
作业提交和其余未实现范围
见 [使用指南](https://github.com/liuzh1206/ares-tools/blob/main/docs/guides/USAGE.md)。

## 文档

- [使用指南](https://github.com/liuzh1206/ares-tools/blob/main/docs/guides/USAGE.md)
- [Python 输入 API](https://github.com/liuzh1206/ares-tools/blob/main/docs/guides/PYTHON_API.md)
- [开发者文档](https://github.com/liuzh1206/ares-tools/blob/main/DEVELOPMENT.md)
- [发布与兼容说明](https://github.com/liuzh1206/ares-tools/blob/main/docs/guides/RELEASE_AND_COMPATIBILITY.md)
- [设计与任务文档](https://github.com/liuzh1206/ares-tools/blob/main/docs/README.md)

## 开发者文档

- [开发环境、模块边界、测试和贡献流程](https://github.com/liuzh1206/ares-tools/blob/main/DEVELOPMENT.md)
- [Python 输入 API](https://github.com/liuzh1206/ares-tools/blob/main/docs/guides/PYTHON_API.md)
- [代码规范](https://github.com/liuzh1206/ares-tools/blob/main/docs/guides/CODING_STANDARDS.md)
- [项目规范](https://github.com/liuzh1206/ares-tools/blob/main/docs/guides/PROJECT_STANDARDS.md)

```bash
python -m pip install -e ".[dev]"
python -m pytest
ruff check .
ruff format --check .
```

构建发行包：

```bash
python -m build --no-isolation
python -m twine check dist/*
```

## 版本变化

### 0.4.0

- 新增原生光学、`ares-pao` 与 ARES-EPC 文本/YAML 结果后处理：`optics extract/plot`、
  `pao extract/plot`、`epc extract/plot`；PAO 绘图覆盖 23 个注册类型并支持输入配置驱动的
  `cond_*`/`linresp.*`，EPC 绘图覆盖 14 个类型。
- 新增 `epc input`：从 ARES TOML 生成 ARES-EPC `phonon`/`elph`/`superconductor` 控制
  输入，支持 89 个注册键、状态化菜单和覆盖保护。
- 新增 `EpcInput` Python API：支持已有输入读取、ARES 模板构造、超导模板、类型化修改和
  原子写出；支持 ARES-EPC 原生写法的加载。
- `optics`、`pao`、`epc` 提取支持 `--format dat`；ARES/PAO/EPC 生成输入带字段注释，
  PAO/ARES TOML 用行内注释，ARES-EPC 用整行注释，枚举字段在注释中解释数值码。
- PAO 投影/U/V/性质输入补常用 ARES 默认参数；EPC 功能/方法开关开启后补缺失基础参数，
  显式值始终优先。
- 交互菜单把输入生成和结果后处理分组，EPC 输入入口移到第 3 项、EPC 结果入口移到第 10 项。

### 0.3.2

- `bands`/`dos` 增加 Origin 友好宽表（`--wide`）和相对 Fermi 选项；宽表可导出
  CSV/TSV/JSON，也可导出 `.dat`。`.dat` 带注释、空格分隔，默认按 prefix 命名，双自旋
  拆成两个文件。
- 后处理和绘图按输入配置的 outdir/prefix 定位；报告缺失时按规范文件名查找，只给 outdir
  且目录里有多个 prefix 时要求指定 prefix，`--file` 放在最后作为兜底。`bands plot` 和
  `dos plot` 也支持 `--file`。
- Bands/DOS 的提取和绘图菜单提供 Config、Prefix、Outdir 和 File；菜单会自动识别 prefix，
  并在多 prefix 歧义时把 Prefix 字段显示为红色。
- NSCF 菜单从 SCF 读入可改的 K-points 和 NBND；自动读到的值保持默认色，手动修改后才变绿。
  `bands` 的 K-points 在用户确认前显示 warning 黄色；其他源态参数仍保留并写成大写。

### 0.3.1

- 新增 `AresInput` Python API：可从初始化、派生或 PAO 模板/已有文件构造输入，读写 ARES
  参数、自动建块，并按 ARES 语法写出。
- 对齐 ARES2026 当前 PAO 阶段规则，同步 `pao_sparse`、`pao_hrs_full_fft` 和模型变换等
  阶段门控。
- `nscf` 接受全部 k 点模式；`bands` 保留 line/explicit 限制，其他任务的 line 模式只给
  warning。
- 生成 TOML 时，包含子数组的数组逐项换行；光学和派生输入补上字段注释；`config init`
  默认按任务命名（SCF 为 `scf.toml`）。
- 自动高对称路径的断开段/PBC 说明改为 note，不再改变菜单确认默认值。
- 补齐 Python classifiers；PyPI 的 Python 版本徽章会在本版本修复。

### 0.3.0

- 新增独立的 `nscf` 输入生成入口，支持直接 k 点和 optics；`config derive` 已移除。
- 新增 PAO `projection`、`uv`、`properties` 三阶段输入生成，properties 菜单可按功能设置
  参数，并自动补入 ARES 默认值。
- 交互菜单增加生成前确认和 warning 提示，表单会显示已填/未填状态，出错后保留已填设置。

### 0.2.0

- 新增 `ares.cell` 写回和结构编辑：超胞、固定原子、真空层、沿 z 居中。
- 真空层可用 `--axis` 选 a/b/c，默认沿 c 轴。
- `vc-relax` 新增 `--cell-dofree`，可设置晶格约束。
- 支持 ARES 原生 optics 的直接 Hartree 参数输入。
- 新增 PAO 投影和 ACBN0/EACBN0 输入生成。
- 交互菜单支持在表单里保留设置、记住当前结构文件，并单独设置覆盖输出。
- 增加 Python 顶层导入接口和说明。
- 菜单文案不再使用 `derive`。

完整记录见 [发布与兼容说明](https://github.com/liuzh1206/ares-tools/blob/main/docs/guides/RELEASE_AND_COMPATIBILITY.md) 和
[GitHub Releases](https://github.com/liuzh1206/ares-tools/releases)。

## 许可证

MIT，见 [LICENSE](https://github.com/liuzh1206/ares-tools/blob/main/LICENSE)。
