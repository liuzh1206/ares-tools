# ares-tools

[![PyPI](https://img.shields.io/pypi/v/ares-tools)](https://pypi.org/project/ares-tools/)
[![Python](https://img.shields.io/pypi/pyversions/ares-tools)](https://pypi.org/project/ares-tools/)
[![CI](https://img.shields.io/github/actions/workflow/status/liuzh1206/ares-tools/ci.yml?branch=main)](https://github.com/liuzh1206/ares-tools/actions/workflows/ci.yml)
[![License](https://img.shields.io/github/license/liuzh1206/ares-tools)](https://github.com/liuzh1206/ares-tools/blob/main/LICENSE)

[ARES 官网](https://ares-docs.mzq.cn/) · [PyPI](https://pypi.org/project/ares-tools/) ·
[GitHub](https://github.com/liuzh1206/ares-tools) ·
[使用指南](https://github.com/liuzh1206/ares-tools/blob/main/docs/guides/USAGE.md) · [开发者文档](https://github.com/liuzh1206/ares-tools/blob/main/DEVELOPMENT.md) ·
[问题反馈](https://github.com/liuzh1206/ares-tools/issues)

`ares-tools` 是 [ARES](https://ares-docs.mzq.cn/) 的输入/输出工具。它可以生成和检查
`ares.toml`，生成 k 点，读写 `ares.cell`，生成 ARES/PAO/EPC 输入，检查运行目录，提取并
绘制能带、DOS、光学、PAO 和 EPC 结果。

## 安装

需要 Python 3.10 或更高版本。安装时会一并装上 `numpy`、`toml`、`ase` 和 `matplotlib`。

```bash
python -m pip install ares-tools
```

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
  默认 `calcType` 为 `phonon`；生成器会写入常用的计算和后处理设置。
- `structure`：扩胞、固定原子、加真空层（默认 c 轴，可用 `--axis` 选 a/b/c）、二维材料沿 z
  居中，并写回 `ares.cell`。菜单表单默认输出分别为 `supercell.cell`、`fix.cell`、
  `vacuum.cell`、`center.cell`。
- `kpoints generate`：支持 `gamma`、`automatic`、`spacing`、`reduced`、`explicit`、`line`，
  以及 ASE 自动路径。
- `bands`、`dos` 子命令：提取能带、总 DOS 和 PDOS，导出 CSV/TSV/JSON、宽表或 `.dat`，
  也可绘图。`.dat` 宽表可带注释，默认按 prefix 命名；双自旋会拆成两个文件。
- `optics` 子命令：提取原生 ARES `.optics.dat`，导出 CSV/TSV/JSON/`.dat`，或画六个介电分量。
- `pao`、`epc` 的提取命令也支持 `--format dat`（Origin 友好的空格分隔宽表）。
- 交互菜单：常用操作都在编号菜单里；菜单顶部固定显示 `Shortcuts: :b back, :q quit`，
  任意输入提示可用 `:b` 返回上一级、`:q` 退出菜单。
- Python 脚本：`AresInput` 和 `EpcInput` 可读取/生成模板、修改参数并写出。
- Python 数据接口：顶层导出 `read_*`、`*_to_dataset`、`render_dataset`、`resolve_data_source`
  和 `plot_*`；结果模块也可以用 `from ares_tools.results import bands, dos, optics, pao, epc`。
- 位置绑定类：`AresRun` 绑定运行目录和 `inspect`，`ResultReader` 按 kind 直接读取结果。
- 结果导出支持 CSV、TSV、JSON 和 `.dat`；图片支持 PNG、PDF、SVG。
- Python API 的 `EpcInput` 支持读取/模板生成、修改参数和写出 ARES-EPC 控制输入。
- 生成的 ARES/PAO/EPC 输入文件带字段注释；枚举字段在注释中说明数值码含义。

ares-tools 不运行 ARES，只处理输入、配置和结果文件。原生 ARES 光学、`ares-pao` 文本结果、
ARES-EPC 文本/YAML 后处理以及 ARES-EPC 控制输入生成已经支持；作业提交和其余未实现范围见
[使用指南](https://github.com/liuzh1206/ares-tools/blob/main/docs/guides/USAGE.md)。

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
按所选性质任务补 ARES 默认参数。`properties` 只生成独立 `ares-pao` 输入，不执行计算；
该输入只含 `[control]` 的 `prefix`/`outdir` 和 `[pao]`，仅在需要能带路径时写 line
`[kpoints]`，其余上下文由 `ares-pao` 从 `<outdir>/<prefix>.input.toml` 快照继承。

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

`phonon`/`elph` 的 `--from` 是 ARES TOML 源，生成的 `structFile` 写成相对输出文件所在目录的
路径；`superconductor` 不需要源。`calcRun` 默认是 `preprocess`，后处理时传
`--calc-run postprocess`。`--set` 可以设置 ARES-EPC 的注册键；生成器会写入常用默认设置，
显式值优先，可用 `--set KEY=false` 关闭某个功能。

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

先输入编号选择功能。表单里的字段也有编号；输入编号即可设置或修改。编号菜单里用 `0`
返回上一层、`q` 退出。任何输入提示处也可以用 `:b` 返回上一级、`:q` 退出菜单；菜单顶部
会一直显示 `Shortcuts: :b back, :q quit`。`:b` 会放弃当前这一项未填完的输入，其他已经
设置好的值保留。表单顶部的 `Current settings` 显示已设置的值，默认值带 `(default)`；
没填的必填项显示红色，填好后变绿。需要留意的值会显示为 warning 黄色。选项可以输入数字，
也可以输入唯一前缀（例如 `a` 代表 `automatic`）。

生成输入时，菜单会先显示对应的 `arestools` 命令和当前设置摘要，有 warning 也会一起显示。
确认后才写文件：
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

选 `Extract bands/eigenvalues` 或 `Plot bands`。提取表单可选择 `Run dir`、Config、Prefix、
Outdir、File、格式、宽表和相对 Fermi；输出留空时，`.dat` 使用默认文件名。绘图表单使用
已解析的能带/本征值数据。

#### 7. DOS/PDOS extraction / plotting

提供 `Extract total DOS`、`Extract PDOS`、`Plot total DOS`、`Plot PDOS`。提取表单同样提供
`Run dir`、Config、Prefix、Outdir、File、spin、格式、宽表和相对 Fermi；`dos plot` 默认以
`eV` 显示并按 Fermi 能平移。

#### 8. PAO results extraction / plotting

提供 `PAO result extraction` 和 `PAO result plot`。按 kind 选择 `eps`、`sigma`、`sigma-dc`、
`hall`、`bands`、`dos`、`cond`、`linresp` 等；绘图表单支持 component/part、column、
temperature、mu、spin 和 label。

#### 9. Optics extraction / plotting

提供 `Optics extraction` 和 `Optics plot`。绘图可设置分量和 real/imag/both。

#### 10. ARES-EPC results

提供 `EPC result extraction` 和 `EPC result plot`；EPC 结果使用固定文件名。提取表单可设置
`Run dir`、Result file、Result kind 和输出；绘图表单可设置 Result kind 和图片输出。

#### 11. Configuration check / apply

`Check configuration` 运行本地配置检查；`Apply section fragment` 把简单顶层 section 片段
合并到目标配置，默认先显示 diff，写入前保留备份。

#### 12–13. Help / Version

`Help` 显示命令帮助；`Version` 显示包版本和 ARES 报告格式版本。

### Python 导入

`AresInput`/`EpcInput` 生成和修改输入，`AresRun`/`ResultReader` 读取运行位置和结果。完整接口、参数和示例见 [Python API](https://github.com/liuzh1206/ares-tools/blob/main/docs/guides/PYTHON_API.md)。

生成 SCF 配置：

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
cfg.write("scf.toml", force=True)
```

生成 ARES-EPC 输入：

```python
from ares_tools import EpcInput

epc = EpcInput.from_ares(
    source="scf.toml",
    output="phonon.in",
    calc_type="phonon",
    q_mesh=(2, 2, 2),
)
epc.write("phonon.in", force=True)
```

读取运行结果：

`AresRun` 绑定运行位置和 `inspect`，`ResultReader` 按 `kind` 直接读取结果：

```python
from ares_tools import AresRun, ResultReader

run = AresRun("RUN", prefix="si")
bands = run.results.bands()
dos = run.results.dos()

reader = ResultReader("RUN", prefix="si")
epc = reader.epc("alpha2f")
```

## 文档

- [使用指南](https://github.com/liuzh1206/ares-tools/blob/main/docs/guides/USAGE.md)
- [Python API](https://github.com/liuzh1206/ares-tools/blob/main/docs/guides/PYTHON_API.md)
- [发布与兼容说明](https://github.com/liuzh1206/ares-tools/blob/main/docs/guides/RELEASE_AND_COMPATIBILITY.md)
- [设计与任务文档](https://github.com/liuzh1206/ares-tools/blob/main/docs/README.md)

## 开发者文档

- [开发环境、模块边界、测试和贡献流程](https://github.com/liuzh1206/ares-tools/blob/main/DEVELOPMENT.md)
- [代码规范](https://github.com/liuzh1206/ares-tools/blob/main/docs/guides/CODING_STANDARDS.md)
- [项目规范](https://github.com/liuzh1206/ares-tools/blob/main/docs/guides/PROJECT_STANDARDS.md)

## 版本变化

### 0.5.2

- 绘图统一升级为科研风格（统一调色板、STIX 数学字体、`Γ` 格式化、发散色图与软填充），
  `plotting/pao.py` 拆分为 `plotting/pao/` 子包；各绘图命令共享 `--figsize`/`--dpi`/`--title`。
- 恢复 `bands plot` 与声子色散图纵轴向内主/次刻度；`dos plot` 默认 `ev` 并对齐 Fermi 平移
  显示 `E - E_F (eV)`；`optics plot` 新增 `--yscale`/`--linthresh`/`--diagonal-only`，
  `pao plot` 新增 `--diagonal-only`/`--energy-window`/`--fermi-energy-ha`，`derived` 改 3×2 网格。
- 结果菜单分离 `Run dir`（`--dir`）与 `Outdir`（`--outdir`）：选择 Config 只在 Outdir 显示
  `CTRL.OUTDIR`（中性色），不再覆写 `Run dir` 或重复传 `--outdir`；手动修改 `Outdir override`
  才变绿并生效。
- 修复输入与结果边界：`nscf --attach-pao` 补齐 `PAO_PROJECTION_DEFAULTS`；
  `dos extract --wide` 保留 PDOS 的 `dos_up`/`dos_down`；EPC 方法默认值大小写不敏感、拒绝
  `NaN`/`Inf` 和缺失键；严格校验 `# ARES optics` 文件头；`--file`/`--kind` 不匹配报错；
  多 kind 输出目录支持含点号目录名；修复配置枚举注释与覆盖保护。

### 0.5.1

- ARES-EPC 输入生成与 `EpcInput` 同步到 ARES-EPC v1.0.0 的 88 个注册键：改用新键名
  （如 `phononTemperatureRangeK`、`phononDosRangeTHz`、`elphBandRange`、
  `elphTemperatureRangeK` 和 `*GiB`/`*MiB` 内存键），新增 `saveElphMatrix`，删除
  `epcSiteSymmetryProjectionMode`、`minSupercellLength`。旧键在 `--set`、
  `EpcInput.set` 和 `EpcInput.load` 中明确报错，不做自动迁移。
- 生成默认值跟随 v1.0.0：展宽三元组改为 `[0.05, 0.5, 0.05]`，DOS/alpha2F 范围写
  `auto`，elph 默认写 `saveElphMatrix = true`；Eliashberg 输入不再强制写入
  `scEliashbergSourceBroadeningEV = 0.05`。
- 超导结果识别 ARES-EPC v1.0.0 的 `artifact: sc_tc`：`sc_mad_tc.yaml` 和
  `sc_mcmillan_tc.yaml` 由顶层 `method` 区分 `sc-mad`/`sc-mcmillan` 并保留 `omega_2_*`
  等条目字段；旧 `sc_mad_tc`/`sc_mcmillan_tc` artifact 标记不再兼容，文件名不变。

### 0.5.0

- 结果菜单读取 ARES/ARES-EPC 输入配置，按输入启用的功能只列出受支持的后处理结果；
  支持 `1,2`、`1-3` 等数字/范围多选。CLI 的 `--kind` 可重复，多结果写入输出目录
  （单结果行为不变）；EPC 结果支持 `--config`，PAO/EPC 未给 kind 时可由输入推导。
- 生成菜单从源输入读取计算状态并回填可编辑设置（NSCF/PAO/EPC），未显示的源设置继续
  保留；菜单显示解析后的计算状态摘要。
- 菜单按实际终端宽度显示，避免状态栏或报错区重复；PAO plot 只显示所选 kind 的相关
  选择器（例如 `eps` 只显示 Component/Part）。
- 交互菜单的 `line` k 点先选 Path source（`1=auto`、`2=text`、`3=file`），再填路径/PBC，
  最后问每段点数；Shift 按 k 点模式校验。菜单顶部固定显示
  `Shortcuts: :b back, :q quit`，任意输入提示可用 `:b` 返回上一级、`:q` 退出菜单；生成
  命令确认页保留 `Current settings` 摘要。
- 生成 ARES/PAO 投影输入时补齐基础设置：`[SYS]` 默认字段、`[ELEC]`、`[SYMMET]`
  （非 hybrid 默认 true，hybrid false），按任务写 `FORCES`/`STRESS`、`[ION]`/`[LATT]`、
  `[OUT]`、`[OPT]` 等；固定势输入移除源 `FORCES`/`STRESS`。`pao properties` 保持最小输入，
  不加 `[SYS]`。
- ARES/PAO 结果表单选定输入配置后，若目录尚未手动修改，会自动跟到输入配置的 outdir；
  手动设置的目录保持不变。
- 所有绘图统一科研风格：衬线字体、无网格/图例边框、300 dpi；除能带图和声子色散图的
  纵轴外，坐标轴使用四边向内的主/次刻度。能带图纵轴只显示数值标签、不画刻度线，单自旋
  为黑色，自旋极化时 spin 1 黑色、spin 2 红色并画在同一张图；声子色散图所有模式同色，
  纵轴同样不画刻度线。`optics plot` 和 PAO `eps`/`sigma` 默认每个张量分量、每个实/虚部
  各占一个独立面板和独立纵轴（`--component all --part both` 共 12 个分组面板）。
- PAO `eps`/`sigma` 支持 `--yscale linear|log|symlog` 和 `--linthresh`：默认 `linear`，
  需要过零/负值数据或跨数量级时用 `symlog`，`log` 只用于全正数据；主刻度为 `10^x`
  形式并带小刻度，菜单同步提供相应字段。
- `pao properties` 输出收敛为最小 `ares-pao` 输入：`[control]` 默认含
  `calculation = "pao"`/`prefix`/`outdir`，加 `[pao]`，`pao_bands` 时补 line `[kpoints]`；
  可用 `--kpoints` 直接提供能带 k 点。outdir 随输出位置重定位，并拒绝覆盖来源输入、
  k 点片段或 `<outdir>/<prefix>.input.toml` 快照。
- 对齐 ARES2026 当前 PAO 输入契约：删除 `pao_mode`/`pao_output`，PAO 阶段由运行入口
  决定；`pao properties` 接受可组装模型的输入且不写模式键，`pao_bands` 要求 line k 路径。
- 支持 ARES2026 新增的 `[parallel]` FFT 输入、`read_*`/PAO 路径重定位，以及新的
  `# node`、PDOS manifest 文本和 `input.toml`/`.pao.log`/`.pao.json` 产物识别。
- ARES/PAO 新格式的 `.dat` 读取按空白列解析；`pao_mode`/`pao_output` 旧来源输入会明确
  报错。

### 0.4.2

- Python 最低支持版本降到 3.10；CI 矩阵覆盖 3.10–3.15。
- 明确运行时依赖下限：`numpy>=1.26.4`、`toml>=0.10.2`、`ase>=3.24`、
  `matplotlib>=3.8.4`。
- EPC 生成输入改为带行内字段注释；`EpcInput.load` 支持行内 `#`/`!` 注释。
- EPC 生成器为 `phonon`/`elph`/`superconductor` 写入常用默认配置，并默认打开常用 phonon
  后处理功能（热力学/DOS/声子谱）和 elph 功能（lambda/alpha2F/phonon self-energy）。
- EPC 的 `structFile` 改为相对输出文件所在目录的路径；ARES-EPC 从运行工作目录解析，
  运行时需从输出目录启动或保持相对路径有效。
- Python 输入 API 的 `render`/`write` 默认带字段注释，并支持 `comments=False`；直接写输入的
  API 函数同样支持关闭注释。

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
