# ares-tools

[![PyPI](https://img.shields.io/pypi/v/ares-tools)](https://pypi.org/project/ares-tools/)
[![Python](https://img.shields.io/pypi/pyversions/ares-tools)](https://pypi.org/project/ares-tools/)
[![CI](https://img.shields.io/github/actions/workflow/status/liuzh1206/ares-tools/ci.yml?branch=main)](https://github.com/liuzh1206/ares-tools/actions/workflows/ci.yml)
[![License](https://img.shields.io/github/license/liuzh1206/ares-tools)](https://github.com/liuzh1206/ares-tools/blob/main/LICENSE)

[PyPI](https://pypi.org/project/ares-tools/) · [GitHub](https://github.com/liuzh1206/ares-tools) ·
[使用指南](https://github.com/liuzh1206/ares-tools/blob/main/docs/guides/USAGE.md) · [开发者文档](https://github.com/liuzh1206/ares-tools/blob/main/DEVELOPMENT.md) ·
[问题反馈](https://github.com/liuzh1206/ares-tools/issues)

`ares-tools` 是 ARES 的输入/输出工具。它可以生成和检查 `ares.toml`，生成 k 点，读写
`ares.cell`，生成 ARES/PAO/EPC 输入，检查运行目录，提取并绘制能带、DOS、光学、PAO
和 EPC 结果。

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
  超胞/位移输入属于 ARES-EPC preprocess，不在本工具内；`structFile` 写相对输出目录的路径，
  默认 `calcType` 为 `phonon`；生成器写入常用 phonon/elph/superconductor 默认参数，并默认
  打开常用 phonon/elph 后处理功能；功能开关的缺失基础参数按 ARES-EPC 默认值补齐。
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
- Python 数据接口：顶层导出 `read_*`、`*_to_dataset`、`render_dataset`、`resolve_data_source`
  和 `plot_*`；结果模块也可以用 `from ares_tools.results import bands, dos, optics, pao, epc`。
- 位置绑定类：`AresRun` 绑定运行目录和 `inspect`，`ResultReader` 按 kind 直接读取结果；
  两者都只转发现有定位/解析逻辑。
- 结果导出支持 CSV、TSV、JSON 和 `.dat`；图片支持 PNG、PDF、SVG。
- Python API 的 `EpcInput` 支持读取/模板生成、修改参数和写出 ARES-EPC 控制输入。
- 生成的 ARES/PAO/EPC 输入文件带字段注释；EPC 和 ARES TOML 都使用行内注释，ARES TOML 对齐到第 32 列、EPC 对齐到第 40 列，Python API 可用 `comments=False` 关闭注释，枚举字段
  在注释中说明数值码含义。

这个包只处理输入、配置和结果文件；ARES 本身由外部程序运行。原生 ARES 光学、
`ares-pao` 文本结果、ARES-EPC 文本/YAML 后处理以及 ARES-EPC 控制输入生成已经支持。
作业提交和其余未实现范围
见 [使用指南](https://github.com/liuzh1206/ares-tools/blob/main/docs/guides/USAGE.md)。

## 安装

需要 Python 3.11 或更高版本。安装时会一并装上 `numpy`、`toml`、`ase` 和 `matplotlib`。

```bash
python -m pip install ares-tools
```

## 使用

### 命令行

各模块的常用入口如下；完整参数和边界说明见 [使用指南](https://github.com/liuzh1206/ares-tools/blob/main/docs/guides/USAGE.md)。

#### inspect

```bash
arestools inspect --dir RUN
```

#### config

```bash
arestools config init --task scf --kpoints automatic --grid 4 4 4 -o scf.toml
arestools config check scf.toml
arestools config apply --target scf.toml --fragment fragment.toml --replace
```

#### nscf

```bash
# 手动 line 路径
arestools nscf --from scf.toml --task bands \
  --kpoints line --path "G:0,0,0;X:0.5,0,0" --npoints 20 -o bands.toml

# 从源结构自动找高对称路径
arestools nscf --from scf.toml --task bands \
  --kpoints line --auto-path --npoints 20 -o bands.toml
```

`nscf` 还支持 `nscf`、`dos`、`pdos`、`optics` 目标和 `--attach-pao`。

#### pao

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

`projection`/`uv` 会补常用投影和 ACBN0/eACBN0 默认参数；`properties` 读取已有投影输入，
按所选性质任务补 ARES 默认参数。`properties` 只生成独立 `ares-pao` 输入，不执行计算。

#### epc

```bash
# phonon 预处理：默认 calcRun = preprocess
arestools epc input --from scf.toml --calc-type phonon \
  --qmesh 2 2 2 -o phonon.in

# phonon 后处理：打开热力学和 DOS
arestools epc input --from scf.toml --calc-type phonon \
  --calc-run postprocess --qmesh 2 2 2 \
  --set calcPhononThermal=true --set calcPhononDos=true -o phonon_post.in

# elph 后处理：打开 lambda/alpha2F
arestools epc input --from scf.toml --calc-type elph \
  --calc-run postprocess --qmesh 2 2 2 --kmesh 4 4 4 \
  --set calcElphLambda=true --set calcElphAlpha2F=true -o elph.in

# 超导输入不需要结构源
arestools epc input --calc-type superconductor --calc-method Eliashberg \
  --set scAlpha2FFile=elph_alpha2f.dat \
  --set scLambdaTotalFile=elph_total_lambda.yaml -o superconduct.in
```

`phonon`/`elph` 的 `--from` 是 ARES TOML 源，生成的 `structFile` 写成相对输出文件所在目录的路径；
`superconductor` 不需要源。`calcRun` 默认是 `preprocess`，后处理显式传
`--calc-run postprocess`。`--set` 可以设置 ARES-EPC 的注册键；启用功能开关时，缺失的
基础参数会按 ARES-EPC 默认值补齐。生成的输入带行内字段注释，注释与 ARES 一样对齐，EPC 使用第 40 列；Python API 默认同样带注释，可传
`comments=False` 关闭。

生成器还会写入常用计算默认值：`phonon` 写入位移、对称性、SCF k 点模式和输出设置，并默认
打开 `calcPhononThermal`/`calcPhononDos`/`calcPhononSpectrum`；`elph` 写入位移、对称性、
`elphNumBands`、波函数来源和可投影性检查，并默认打开 `calcElphLambda`/`calcElphAlpha2F`/
`calcElphPhononSelfEnergy`；`superconductor` 写入 `scMuStar`、`scAlpha2FFile` 和
`scLambdaTotalFile`。显式 `--set` 值优先，可用 `--set KEY=false` 关闭某个默认功能。
`diagonal` phonon 需要显式 `qMeshFine` 才能做热力学/DOS，因此不自动打开这两个功能。

#### structure

```bash
arestools structure supercell ares.cell --repeat 2 2 1 -o super.cell
arestools structure fix ares.cell --atoms 1-3,5 --axes xz -o fixed.cell
arestools structure vacuum ares.cell --thickness 15 --axis c -o slab.cell
arestools structure align-z slab.cell -o centered.cell
```

#### kpoints

```bash
arestools kpoints generate --mode automatic --grid 4 4 4 -o kpoints.toml
arestools kpoints generate --mode line --auto-path --structure ares.cell -o kpoints.toml
```

二维材料通常把 c 轴留作真空方向。line 路径的 PBC（periodic boundary conditions，周期边界条件）是 a/b/c
三个晶格方向的周期开关：`1` 表示周期，`0` 表示隔离（默认 `1 1 1`）。常见写法：

- 3D 晶体：`--pbc 1 1 1`
- 2D 片层（c 轴为真空）：`--pbc 1 1 0`
- 1D 链：`--pbc 1 0 0`

自动路径会根据 `ares.cell` 和 `--pbc` 生成默认高对称路径；有多段时只采用第一段并给出
warning，其余段用 `--path` 手动提供。

#### 结果提取与绘图

##### bands

```bash
arestools bands extract --dir RUN --format csv -o bands.csv
arestools bands extract --dir RUN --wide --format dat -o bands_wide.dat
arestools bands plot --dir RUN -o bands.png
```

##### dos

```bash
arestools dos extract --dir RUN --kind total --format csv -o dos.csv
arestools dos extract --dir RUN --kind pdos --wide --format dat -o pdos_wide.dat
arestools dos plot --dir RUN --kind pdos -o pdos.png
```

##### optics

```bash
arestools optics extract --dir RUN --format csv -o optics.csv
arestools optics extract --dir RUN --format dat -o optics.dat
arestools optics plot --dir RUN -o optics.png
```

##### pao

```bash
arestools pao extract --dir RUN --kind eps --format dat -o pao_eps.dat
arestools pao plot --dir RUN --kind eps -o pao_eps.png
arestools pao plot --dir RUN --kind sigma-dc --column sigma_xx --temperature 300 -o sigma.png
```

PAO plot 覆盖 23 个注册类型，并支持输入配置驱动的 `cond`/`linresp`。

##### epc

```bash
arestools epc extract --dir RUN --kind alpha2f --format dat -o alpha2f.dat
arestools epc plot --dir RUN --kind alpha2f -o alpha2f.png
```

结果默认输出到 stdout；`-o FILE` 写文件，覆盖已有文件要加 `--force`。`bands`/`dos` 的
`--format dat` 省略 `-o` 时写 `<prefix>.arestools.<kind>.dat`，双自旋会拆成
`.up.dat`/`.down.dat`；`optics`/`pao`/`epc` 的 `dat` 用 `-o FILE` 保存。

数据和绘图默认按输入配置的 outdir/prefix 定位；报告缺失或未声明该产物时按规范文件名
查找。只给 `--outdir` 且没有指定 prefix 时，如果目录里有多个不同 prefix，会报错并要求
用 `--prefix` 指定；`--file FILE` 是最后的显式兜底。完整参数见
[使用指南](https://github.com/liuzh1206/ares-tools/blob/main/docs/guides/USAGE.md)。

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

先输入编号选择功能。表单里的字段也有编号；输入编号即可设置或修改。`0` 返回上一层，
`q` 退出。表单顶部的 `Current settings` 显示已设置的值，默认值带 `(default)`；没填的
必填项显示红色，填好后变绿。需要留意的值会显示为 warning 黄色。选项可以输入数字，
也可以输入唯一前缀（例如 `a` 代表 `automatic`）。

生成输入时，菜单会先显示对应的 `arestools` 命令，有 warning 也会一起显示。确认后才写文件：
有 warning 时默认不继续，输入 `y` 才会继续；没有 warning 时直接回车即可。生成成功后退出
菜单；如果命令失败，会留在当前表单，已经填好的内容不会丢，改完可以重新提交。

#### 1. SCF/relax input generation

1. 按编号设置 `Task`、`Structure / output directory`、`K-points`；需要时再改
   `Advanced settings` 和 `Output path`。
2. 选 `Generate input file and exit`，检查命令后确认。
3. 输入文件写到 `Output path` 指定的位置。

#### 2. NSCF / PAO input generation

固定势任务：

1. 选 `1. Fixed-potential input (NSCF/bands/DOS/PDOS/optics)`。
2. 在 `Calculation` 里选任务并设置 `Source SCF input`。
3. 选定 Source SCF 后，菜单会从源配置读入 `K-points` 和 `NBND`。自动读到的值保持默认
   颜色，手动修改后才变绿。
4. `bands` 的 K 点需要单独确认。选定 SCF 后，`K-points` 先显示 warning 黄色；设成
   `line` 或 `explicit` 后才变绿。其他任务默认复用 SCF 网格，也可以直接修改。
5. 需要时设置 `NBND`；选 `nscf` 时可以加 PAO，选 optics 时再设置光学参数，然后
   选 `Create input` 并确认。

PAO 任务直接选 `2. Generate PAO projection input`、`3. Generate PAO U/V solve input`
或 `4. Generate PAO properties input`：先做 projection，再用投影文件做 properties；
properties 的 `Function parameters` 可以设置各功能的参数。菜单里不显示的结构、赝势、
XC、nspin、cutoff 和 FFT grid 等参数，仍会从 Source SCF 保留下来，并在生成输入时写成
大写。

#### 3. ARES-EPC input generation

1. 选 `Source ARES TOML (structFile)`；`phonon`/`elph` 必填，`superconductor` 不需要。
2. 选 `Calculation`（phonon/elph/superconductor）、`Method`、`Run stage`。
3. 非对角方法填 q mesh，`elph` 再填 k mesh；对角方法填 9 个整数的 SuperMatrix。
4. 需要时在 `Extra settings` 中写 `key=value`（分号分隔），再设置 Output config 和
   Overwrite output。
5. 提交前会显示等价命令；`--dry-run` 预检，确认后才写文件。

功能开关在 `Extra settings` 中设置；生成器会把缺失的基础参数按 ARES-EPC 默认值补上。
`calcRun` 默认是 `preprocess`，后处理需要显式设置 `postprocess`。

#### 4. Structure editing

先选 `Structure file (ares.cell)`，再选操作：

- `Supercell`：输入三个重复数。
- `Fix atoms`：输入 1-based 原子编号/范围和固定方向（如 `xz`）。
- `Add vacuum layer`：输入每侧真空厚度和轴。
- `Center atoms along z`：把二维结构的原子沿 c 轴居中。

#### 5. Run inspection

设置运行目录、输入配置、prefix 和 outdir 后运行；表单会读取报告和产物清单，结果与
`arestools inspect` 一致。

#### 6. Bands extraction / plotting

选 `Extract bands/eigenvalues` 或 `Plot bands`。提取表单可选择 Config、Prefix、Outdir、
File、格式、宽表和相对 Fermi；输出留空时，`.dat` 使用默认文件名。绘图表单使用已解析的
能带/本征值数据。

#### 7. DOS/PDOS extraction / plotting

提供 `Extract total DOS`、`Extract PDOS`、`Plot total DOS`、`Plot PDOS`。提取表单同样提供
Config、Prefix、Outdir、File、spin、格式、宽表和相对 Fermi。

#### 8. PAO results extraction / plotting

提供 `PAO result extraction` 和 `PAO result plot`。按 kind 选择 `eps`、`sigma`、`sigma-dc`、
`hall`、`bands`、`dos`、`cond`、`linresp` 等；绘图表单支持 component/part、column、
temperature、mu、spin 和 label。

#### 9. Optics extraction / plotting

提供 `Optics extraction` 和 `Optics plot`。绘图可设置分量和 real/imag/both。

#### 10. ARES-EPC results

提供 `EPC result extraction` 和 `EPC result plot`；EPC 结果使用固定文件名。提取表单可设置
Result directory、Result file、Result kind 和输出；绘图表单可设置 Result kind 和图片输出。

#### 11. Configuration check / apply

`Check configuration` 运行本地配置检查；`Apply section fragment` 把简单顶层 section 片段
合并到目标配置，默认先显示 diff，写入前保留备份。

#### 12–13. Help / Version

`Help` 显示命令帮助；`Version` 显示包版本和 ARES 报告 schema。

### Python 导入

包顶层直接导出输入、结构、结果、绘图函数和位置绑定类；需要按模块访问时也可以导入
`ares_tools.results` 或 `ares_tools.plotting`。

| CLI 功能 | 导入入口 |
| --- | --- |
| `inspect` | `inspect_run`、`inspect_payload` |
| `config init/check/apply` | `write_init_config`/`AresInput.from_init`、`check_config`、`apply_fragment` |
| `nscf`、`pao projection/uv` | `AresInput.from_derived`、`derive_config` |
| `pao properties` | `AresInput.from_pao_properties`、`build_pao_config`、`generate_pao_config` |
| `epc input` | `EpcInput.from_ares`、`EpcInput.from_superconductor` |
| `structure` | `read_structure`、`supercell`、`fix_atoms`、`vacuum`、`align_z`、`write_structure` |
| `kpoints generate` | `build_fragment`、`render_fragment`、`ase_auto_path` |
| `bands`/`dos`/`optics`/`pao`/`epc` 提取 | `resolve_data_source` + `read_*` + `*_to_dataset` + `render_dataset` |
| `bands`/`dos`/`optics`/`pao`/`epc` 绘图 | `plot_*` |
| `pao plot --kind cond/linresp` | `resolve_result_root` + `parameterized_cond_targets`/`parameterized_linresp_targets` + `read_pao_dataset` + `plot_pao_parameterized` |
| 绑定运行/结果位置 | `AresRun`、`AresRun.results`、`ResultReader` |
| 交互菜单 | `run_menu`、`main` |
| `--help` / `--version` | `main(["--help"])`、`main(["--version"])`、`__version__` |

#### AresRun / ResultReader

`AresRun` 绑定一次运行位置，`inspect` 和结果读取共用同一组 `config`/`prefix`/`outdir`：

```python
from ares_tools import AresRun

run = AresRun("RUN", prefix="si")
context = run.inspect()
payload = run.inspect_payload()

bands = run.results.bands()
dos = run.results.dos()
optics = run.results.optics()
```

只需要读结果时，可以直接用 `ResultReader`：

```python
from ares_tools import ResultReader

reader = ResultReader(
    "RUN",
    config="RUN/ares.toml",
    prefix="si",
    outdir="RUN/out",
)

bands = reader.bands()
dos = reader.dos()
pdos = reader.pdos()
optics = reader.optics()
```

PAO 和 EPC：

```python
reader = ResultReader("RUN", prefix="workflow")

sigma = reader.pao("sigma-dc")
eps = reader.pao_eps()
table = reader.pao_table("sigma-dc")
series = reader.pao_series("cond")

epc = reader.epc("alpha2f")
epc_table = reader.epc_table("total-lambda")
phonon = reader.phonon_spectrum()
```

每个读取方法都接受 `file=` 作为显式兜底；其他定位参数在构造 `AresRun`/`ResultReader` 时
传入。类不缓存结果、不写文件，也不实现新的文件名规则；底层函数仍可单独使用。

#### 输入与配置

```python
from ares_tools import AresInput, EpcInput

cfg = AresInput.from_init(
    task="scf",
    structure_path="ares.cell",
    output_path="scf.toml",
    kpoints_fragment={"mode": "gamma"},
    prefix="si",
)
cfg.set("SYS.ECUT", 60.0)
cfg.write("scf.toml", force=True)

epc = EpcInput.from_ares(
    source="scf.toml",
    output="elph.in",
    calc_type="elph",
    q_mesh=(2, 2, 2),
    k_mesh=(4, 4, 4),
)
epc.set("calcElphLambda", True)
epc.write("elph.in")
```

固定势和 PAO 输入用 `from_derived`；PAO 性质输入用 `from_pao_properties`：

```python
from ares_tools import AresInput, build_fragment

nscf = AresInput.from_derived(
    source_path="scf.toml",
    task="bands",
    output_path="bands.toml",
    kpoints_fragment=build_fragment("line", path=[["G", 0, 0, 0], ["X", 0.5, 0, 0]], npoints=20),
)
nscf.write("bands.toml", force=True)

projection = AresInput.from_derived(
    source_path="scf.toml",
    task="pao",
    output_path="pao_projection.toml",
    pao_intent="projection",
)
projection.write("pao_projection.toml", force=True)
uv = AresInput.from_derived(
    source_path="scf.toml",
    task="pao",
    output_path="pao_uv.toml",
    pao_intent="uv",
    pao_options={"pao_acbn0": True},
)
uv.write("pao_uv.toml", force=True)
properties = AresInput.from_pao_properties(
    source_path="pao_projection.toml",
    output_path="pao_properties.toml",
    overrides={"pao_dos": True},
)
properties.write("pao_properties.toml", force=True)
```

已有 EPC 输入可以读取后单独修改：

```python
from ares_tools import EpcInput

cfg = EpcInput.load("elph.in")
cfg.set("calcRun", "postprocess")
cfg.set("dispAmplitude", 0.02)
cfg.write("elph.in", force=True)
```

`AresInput.render()` 和 `write()` 默认输出带字段注释的 ARES TOML；`EpcInput.render()` 输出
ARES-EPC 行内注释，并按 ARES 的规则对齐 `#`。两者都支持 `comments=False` 输出或写入无注释文本。
EPC 输入支持 89 个注册键，`load` 兼容原生无引号标量、无方括号数组和整行或行内 `#`/`!` 注释。

`EpcInput.write(..., dry_run=True)` 对应 `epc input --dry-run`。

#### 结构与运行

```python
from ares_tools import inspect_payload, inspect_run, read_structure, supercell, write_structure

run = inspect_run("RUN")
payload = inspect_payload(run)
structure = read_structure("ares.cell")
write_structure(supercell(structure, (2, 2, 1)), "super.cell")
```

`inspect_run` 返回运行目录的 `RunContext`，包含配置、报告和 `artifacts` 清单；
`inspect_payload` 返回 `inspect --json` 使用的字典。结构编辑还可使用 `vacuum`、`fix_atoms`
和 `align_z`。

#### 配置生成与检查

```python
from ares_tools import (
    apply_fragment,
    build_derived_config,
    build_init_config,
    build_pao_config,
    check_config,
    derive_config,
    generate_pao_config,
    write_init_config,
)

document = build_init_config(
    task="scf",
    structure_path="ares.cell",
    output_path="scf.toml",
    kpoints_fragment={"mode": "gamma"},
)
report = check_config("scf.toml")
```

`build_init_config`/`build_derived_config`/`build_pao_config` 只返回文档，不写文件；
`write_init_config`/`derive_config`/`generate_pao_config` 直接写出输入并保留覆盖保护，默认带字段注释，
可用 `comments=False` 写出纯 TOML；
`check_config` 返回本地检查报告（`.as_dict()` 对应 `--json`），`apply_fragment` 合并简单
顶层 section 片段。`derive_config`/`generate_pao_config` 的 `dry_run=True` 对应 CLI 的
`--dry-run`。

#### k 点

```python
from pathlib import Path
from ares_tools import KPOINT_MODES, ase_auto_path, build_fragment, render_fragment

fragment = build_fragment("automatic", grid=(4, 4, 4))
Path("kpoints.toml").write_text(render_fragment(fragment), encoding="utf-8")
```

`KPOINT_MODES` 列出支持的采样模式；`ase_auto_path` 用于自动高对称路径。

```python
from ares_tools import ase_auto_path, build_fragment, read_structure

nodes, notes = ase_auto_path(read_structure("ares.cell"), pbc=(1, 1, 0))
fragment = build_fragment("line", path=nodes, npoints=20)
```

CLI 的 `--auto-path` 对应 `ase_auto_path` + `build_fragment`：把得到的 `fragment` 传给
`write_init_config`、`AresInput.from_init` 或 `AresInput.from_derived`。

#### 交互菜单

```python
from ares_tools import run_menu

run_menu()
```

`run_menu()` 使用与 `arestools` 相同的编号菜单；`main(["--help"])` 和
`main(["--version"])` 分别对应 CLI 的帮助和版本入口。

#### 结果数据

```python
from ares_tools import (
    bands_to_dataset,
    read_bands,
    read_dos,
    read_epc_dataset,
    read_epc_table,
    read_optics,
    read_pao_dataset,
    read_pao_eps,
    read_pao_table,
    read_pdos,
    read_phonon_dos,
    read_phonon_spectrum,
    read_phonon_thermal,
    read_alpha2f,
    render_dataset,
)

bands = read_bands("RUN/si.bands.dat")
dos = read_dos("RUN/si.dos.dat")
pdos = read_pdos("RUN/si.pdos.dat")
optics = read_optics("RUN/si.optics.dat")
pao_eps = read_pao_eps("RUN/workflow.pao.eps.dat")
pao_table = read_pao_table("RUN/workflow.pao.sigma.dat")
epc_alpha2f = read_alpha2f("RUN/elph_alpha2f.dat")
epc_table = read_epc_table("RUN/elph_total_lambda.yaml")

csv_text = render_dataset(bands_to_dataset(bands), "csv")
```

结果对象提供解析后的行和元数据；`*_to_dataset` 和 `render_dataset` 用于 CSV/TSV/`.dat`/
JSON 导出。`read_bands` 也支持读取 eigen 表；`read_epc_dataset` 返回通用 `Dataset`。
`detect_pao_plot_kind` 和 `detect_epc_kind` 用于按文件内容识别绘图类型。

#### 从输入文件 / outdir（prefix）定位结果

`resolve_data_source` 复用命令行相同的定位规则：输入配置中的 outdir/prefix 优先，显式
prefix/outdir 可覆盖，目录匹配有多个 prefix 且未指定时要求指定，`file=` 是最后的兜底。
`ResultReader` 是这组规则的类封装；下面的函数级例子用于需要直接控制 `kinds`/`fixed_files`
的场景。

```python
from ares_tools import bands_to_dataset, read_bands, render_dataset, resolve_data_source

source = resolve_data_source(
    "RUN",
    config="RUN/ares.toml",
    prefix="si",
    outdir="RUN/out",
    kinds=("bands", "eigen"),
)
bands = read_bands(source.artifact)
csv_text = render_dataset(bands_to_dataset(bands), "csv")
```

PAO 和 EPC 的结果类型使用对应常量和固定文件名：

```python
from ares_tools import (
    EPC_FIXED_FILES,
    EPC_KIND_ARTIFACTS,
    PAO_KIND_ARTIFACTS,
    read_alpha2f,
    read_pao_eps,
    resolve_data_source,
)

pao_source = resolve_data_source("RUN", prefix="workflow", kinds=(PAO_KIND_ARTIFACTS["eps"],))
pao_eps = read_pao_eps(pao_source.artifact)

artifact = EPC_KIND_ARTIFACTS["alpha2f"]
epc_source = resolve_data_source(
    "RUN",
    kinds=(artifact,),
    fixed_files={artifact: EPC_FIXED_FILES[artifact]},
)
epc = read_alpha2f(epc_source.artifact)
```

#### 自定义绘图

读出的数据可以直接取 `rows`、`columns` 和 metadata 交给自己的 matplotlib 或导出流程：

```python
import matplotlib.pyplot as plt
from ares_tools import ResultReader

results = ResultReader("RUN", prefix="si")
dos = results.dos()
energy = [row.energy_ev for row in dos.rows]
values = [row.dos_states_per_ev for row in dos.rows]
plt.plot(energy, values)
plt.xlabel("Energy (eV)")
plt.ylabel("DOS (states/eV)")
plt.savefig("my_dos.png")
```

也可以使用包内绘图函数：

```python
from ares_tools import (
    plot_alpha2f,
    plot_bands,
    plot_dos,
    plot_epc_table,
    plot_optics,
    plot_pao_eps,
    plot_pao_table,
    read_alpha2f,
    read_bands,
    read_dos,
    read_epc_table,
    read_optics,
    read_pao_dataset,
    read_pao_eps,
)

plot_bands(read_bands("RUN/si.bands.dat"), "bands.png")
plot_dos(read_dos("RUN/si.dos.dat"), "dos.png")
plot_optics(read_optics("RUN/si.optics.dat"), "optics.png")
plot_pao_eps(read_pao_eps("RUN/workflow.pao.eps.dat"), "pao_eps.png")
plot_pao_table("sigma", read_pao_dataset("RUN/workflow.pao.sigma.dat"), "pao_sigma.png")
plot_epc_table("total-lambda", read_epc_table("RUN/elph_total_lambda.yaml"), "lambda.png")
plot_alpha2f(read_alpha2f("RUN/elph_alpha2f.dat"), "alpha2f.png")
```

#### 模块级导入

需要更细的类型或检测函数时，按模块导入：

```python
from ares_tools.results import bands, dos, optics, pao, epc
from ares_tools.plotting import plot_bands, plot_dos, plot_optics, plot_pao_table, plot_epc_table

bands_data = bands.read("RUN/si.bands.dat")
dataset = bands.to_dataset(bands_data)
```

顶层还导出 `Dataset`、`ColumnSpec`、`resolve_result_root` 等辅助接口；完整列表见
[Python API](https://github.com/liuzh1206/ares-tools/blob/main/docs/guides/PYTHON_API.md)。

## 文档

- [使用指南](https://github.com/liuzh1206/ares-tools/blob/main/docs/guides/USAGE.md)
- [Python API](https://github.com/liuzh1206/ares-tools/blob/main/docs/guides/PYTHON_API.md)
- [开发者文档](https://github.com/liuzh1206/ares-tools/blob/main/DEVELOPMENT.md)
- [发布与兼容说明](https://github.com/liuzh1206/ares-tools/blob/main/docs/guides/RELEASE_AND_COMPATIBILITY.md)
- [设计与任务文档](https://github.com/liuzh1206/ares-tools/blob/main/docs/README.md)

## 开发者文档

- [开发环境、模块边界、测试和贡献流程](https://github.com/liuzh1206/ares-tools/blob/main/DEVELOPMENT.md)
- [Python API](https://github.com/liuzh1206/ares-tools/blob/main/docs/guides/PYTHON_API.md)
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

### Unreleased

- EPC 生成输入改为在参数值后写行内字段注释，并按第 40 列规则对齐 `#`；`EpcInput.load`
  支持行内 `#`/`!` 注释。
- EPC 生成器为 `phonon`/`elph`/`superconductor` 写入常用默认配置，并默认打开常用 phonon
  后处理功能（热力学/DOS/声子谱）和 elph 功能（lambda/alpha2F/phonon self-energy）。
- EPC 的 `structFile` 改为相对输出文件所在目录的路径；ARES-EPC 从运行工作目录解析，运行时需从输出目录启动或保持相对路径有效。
- 新增 phonon/elph 预处理示例夹具，覆盖行内注释和 ARES-EPC 预处理验证。
- Python 输入 API 的 `render`/`write` 默认带字段注释，并支持 `comments=False`；直接写输入的 API 函数同样支持关闭注释。

### 0.4.1

- 新增 `AresRun`/`ResultReader` 位置绑定类：统一绑定 `config`/`prefix`/`outdir` 并提供
  `inspect`、PAO/EPC/bands/DOS/optics 结果读取方法。
- Python 顶层补充与 CLI 对应的结果读取、数据导出、绘图、k 点生成、配置写入和运行入口；
  结果数据可通过 `resolve_data_source` 或 `ResultReader` 定位后直接交给用户自己的绘图流程。
- README 按命令行、交互菜单、Python 导入三个层面按模块重组，并补充 EPC 输入/修改示例。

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
