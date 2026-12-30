# Python API

这个文档覆盖输入与结果数据的 Python 接口：`AresInput`/`EpcInput` 生成和修改输入，
`AresRun`/`ResultReader` 绑定运行位置，`resolve_data_source`/`read_*`/`*_to_dataset`
定位、读取和转换结果，`render_dataset` 导出，`plot_*` 绘图。

`AresInput` 把现有配置模板和 ARES 名称/枚举规则包装成一个可写对象：模板里没有的块会在
设置参数时自动创建，写出时统一成 ARES 大写名称、数字枚举和布尔值。

## 1. 从模板开始

`from_init` 生成自包含任务模板；`from_derived` 生成固定势任务；`from_pao_properties`
生成独立 `ares-pao` 性质模板。这些入口只构造对象，不写文件：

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
cfg.set("SPEC[0].PSEUDO", "Si.upf")

cfg.set("ADV.DFTU.DFTUON", True)
cfg.append("ADV.DFTU.UHUBB", {"SPECTYPE": "Si", "ORBITAL": "3d", "U": 0.35})

cfg.write("ares.toml", force=True)
```

`output_path` 用来计算模板里的相对路径，所以一般填最终的输出路径。之后修改参数再写出时，
路径字段按你填入的值保留；如果换目录输出，需要同步修改 `CTRL.STRUCT`、`CTRL.PPDIR` 等
路径字段。

其他入口：

```python
# 读取已有输入
cfg = AresInput.load("scf.toml")
cfg.set("SYS.NBND", 16)
cfg.write("scf.toml", force=True)
```

```python
# 从已有 SCF 源派生 fixed-potential 任务
cfg = AresInput.from_derived(
    source_path="scf.toml",
    task="bands",
    output_path="bands.toml",
    kpoints_path="kpoints.toml",
    nbnd=16,
)
```

```python
# 从投影输入生成独立 ares-pao 性质输入
cfg = AresInput.from_pao_properties(
    source_path="pao_projection.toml",
    output_path="pao_properties.toml",
    overrides={"pao_dos": True},
)
```

`from_pao_properties` 生成 `files` 输入。除了性质任务，也可以用 `pao_sparse`、
`pao_hrs_full_fft` 或非默认模型变换满足 `files` 模式要求；`projection`/`uv` 会拒绝这些
独立后续处理设置。

生成的文档只含 `[control]` 的 `calculation = "pao"`/prefix/outdir、`[pao]`，以及在选中
`pao_bands` 时含 line `[kpoints]`；其他上下文由 `ares-pao` 从
`<outdir>/<prefix>.input.toml` 快照继承。outdir 按输出文件所在目录重定位，来源默认使用
`ares`/`./`。`from_pao_properties` 也接受 `kpoints_fragment=` 或 `kpoints_path=` 为
`pao_bands` 提供显式 line k 点；`validate()`/`check_config` 接受这种不带 `[[SPEC]]` 的
最小 PAO 输入，不报缺 species 或错误的 line k 点 warning。

`from_derived` 和 `from_pao_properties` 的生成提示放在 `cfg.notices` 里：

```python
for notice in cfg.notices:
    print(notice)
```

也可以包装已有字典：

```python
from ares_tools import AresInput, build_derived_config

document, notices = build_derived_config(...)
cfg = AresInput.from_document(document, notices=notices)
```

## 2. 修改参数

参数路径用 ARES 块和键名，点号分隔；表数组用 `[index]`：

```python
cfg.set("CTRL.PREFIX", "si")
cfg.set("SYS.ECUT", 60.0)
cfg.set("SYS.DIPOLE.AXIS", "z")  # 自动创建 [SYS.DIPOLE]
cfg.set("CTRL.STATS.TIMING", "detailed")  # 自动创建 [CTRL.STATS]
cfg.set("SPEC[0].PSEUDO", "Si.upf")
```

每一段都接受两种写法：

- ARES 官方大写名，例如 `SYS`、`CTRL`、`SPEC`、`PAO`、`KMODE`；
- 规范小写名，例如 `system`、`control`、`species`、`pao`、`mode`。

`SYSTEM`、`CONTROL` 这类不是合法拼写；`SYS` 的规范名是 `system`。值接受 ARES 枚举词或
数字编号，布尔值接受 `true`/`false` 或 `1`/`0`。`get` 返回规范化后的值：

```python
cfg.set("KPTS.KMODE", "automatic")
cfg.set("OUT.SAVEWFC", 0)
cfg.get("KPTS.KMODE")  # "automatic"
cfg.get("OUT.SAVEWFC")  # False
```

常用路径示例：

| 路径 | 含义 |
| --- | --- |
| `CTRL.CALC` | 计算类型 |
| `CTRL.STRUCT` / `CTRL.PPDIR` | 结构和赝势目录 |
| `CTRL.PREFIX` / `CTRL.OUTDIR` | 前缀和输出目录 |
| `SYS.ECUT` / `SYS.ERHO` | 波函数和电荷密度截断 |
| `SYS.DFT` / `SYS.XCBACK` | 泛函和 XC backend |
| `SYS.NSPIN` / `SYS.NBND` | 自旋和带数 |
| `KPTS.KMODE` / `KPTS.KGRID` / `KPTS.KSHIFT` | k 点模式和网格 |
| `SPEC[0].LABEL` / `SPEC[0].PSEUDO` | 第 1 个物种 |
| `ADV.DFTU.DFTUON` / `ADV.DFTU.UHUBB` | DFT+U 开关和 Hubbard 条目 |
| `PAO.PAODOS` / `PAO.PAOOPT` | PAO 任务开关 |

## 3. 自动建块和数组

- 设置参数时，中间缺少的表会自动创建。例如模板里没有 `[SYS]` 或 `[SYS.DIPOLE]`，执行
  `cfg.set("SYS.DIPOLE.AXIS", "z")` 就会补出这两层。
- 标量参数直接 `set`；表数组先保持已有条目，用 `[index]` 改已有条目，用 `append` 加新条目。
- 表数组不会因为索引越界自动补空条目，索引越界会报错并提示先用 `append`。可用的 append
  写法例如：

  ```python
  cfg.append("ADV.DFTU.UHUBB", {"SPECTYPE": "Si", "ORBITAL": "3d", "U": 0.35})
  ```

- `remove` 删除参数；它不会自动重排列表或清理空的父块。
- `get` 读不到路径时返回 `default`（默认 `None`）。

## 4. 写出和检查

```python
print(cfg.render())  # ARES TOML 文本
cfg.write("ares.toml")  # 默认拒绝覆盖已有文件
cfg.write("ares.toml", force=True)
```

- `render` 和 `write` 使用 ARES 官方大写名称、数字枚举、`true`/`false`。
- `render` 和 `write` 默认带字段注释；传 `comments=False` 输出纯 TOML。
- `write` 默认先做本地 `config check`；有 error 时不写文件，可以先用 `validate()` 查看：
  ```python
  report = cfg.validate()
  print(report.ok)
  print(report.errors)
  ```
  本地检查覆盖名称、类型、基本范围、块和部分任务一致性；完整的源态和科学检查仍由 ARES
  自身完成。确实需要写出未通过本地检查的中间稿时，传 `validate=False`。
- `to_dict()` 返回规范小写名称和枚举词的模型；`to_ares_dict()` 返回 ARES 写出形式。
- 从文件读入的未知字段会保留，`cfg.unknown_fields()` 和 `validate().warnings` 会报告。
  `set` 不接受当前词表之外的名称，避免把拼写错误写进可运行输入。

## 5. 完整示例：批量修改派生任务

```python
from pathlib import Path
from ares_tools import AresInput

source = Path("scf.toml")

for nbnd in (16, 20, 24):
    cfg = AresInput.from_derived(
        source_path=source,
        task="bands",
        output_path=f"bands_nbnd{nbnd}.toml",
        kpoints_path="kpoints.toml",
        nbnd=nbnd,
    )
    cfg.set("SYS.DFT", "pbe0")
    cfg.set("SYS.DIPOLE.AXIS", "z")
    cfg.write(f"bands_nbnd{nbnd}.toml", force=True)
```

运行前建议先调用一次 `cfg.validate()`，再交给 `ares` 运行。

## 6. ARES-EPC 控制输入

`EpcInput` 和 `AresInput` 一样支持“构造模板 → 改参数 → 写出”：

```python
from ares_tools import EpcInput

# 从 ARES TOML 模板生成 phonon/elph 控制输入，不立即写文件
elph = EpcInput.from_ares(
    source="scf.toml",
    output="elph.in",
    calc_type="elph",
    q_mesh=(2, 2, 2),
    k_mesh=(4, 4, 4),
)
elph.set("dispAmplitude", 0.02)
elph.set("calcPhononThermal", True)
elph.write("elph.in")

# 超导输入不需要结构源
sc = EpcInput.from_superconductor(output="superconduct.in")
sc.set("scAlpha2FFile", "elph_alpha2f.dat")
sc.set("scLambdaTotalFile", "elph_total_lambda.yaml")
sc.write("superconduct.in")
```

读取已有 EPC 输入后修改：

```python
cfg = EpcInput.load("elph.in")
cfg.set("calcRun", "postprocess")
cfg.write("elph.in", force=True)
```

`EpcInput.render()` 和 `write()` 默认带字段注释；传 `comments=False` 可关闭。枚举字段的注释
会列出数值码含义。

`set` 接受 Python `str`、`bool`、数字和数字序列；字符串自动加双引号，布尔写成
`true`/`false`，数组写成方括号。`load` 读取已有 `key = value` 文件，顺序保持不变；
`load` 兼容 ARES-EPC 原生的无引号标量、无方括号数组和 `#`/`!` 行内或整行、`/` 整行注释。
`write` 默认拒绝覆盖已有文件，`force=True` 才替换。`from_ares`/`from_superconductor`
会写入每类计算的常用默认设置，显式设置优先；`extra` 可覆盖或关闭这些设置。`EpcInput` 已从
`ares_tools` 顶层导出。
`EpcInput.write(..., dry_run=True)` 只做输出检查和渲染，不写文件，对应 `epc input --dry-run`。
`EpcInput.from_ares`/`from_superconductor` 生成的 `structFile` 写成相对输出文件所在目录的路径。

## 7. 结果定位、读取、导出与绘图

结果读取函数接收文件路径。需要从输入配置、outdir 或 prefix 定位结果时，先用
`resolve_data_source`，定位规则和 CLI 完全一致：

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
text = render_dataset(bands_to_dataset(bands), "csv")
```

`resolve_data_source` 的 `kinds` 支持 `bands`/`eigen`、`dos`/`pdos`、`optics` 以及 PAO/EPC
的 artifact 类型。PAO/EPC 可用顶层常量取得类型和固定文件名：

```python
from ares_tools import (
    EPC_FIXED_FILES,
    EPC_KIND_ARTIFACTS,
    EPC_PLOT_KINDS,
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

读取和导出接口：

- 能带：`read_bands`、`filter_bands`、`bands_to_dataset`、`bands_to_wide_dataset`。
- DOS：`read_dos`、`read_pdos`、`dos_to_dataset`、`dos_to_wide_dataset`。
- 光学：`read_optics`、`optics_to_dataset`。
- PAO：`read_pao_table`、`read_pao_eps`、`read_pao_dataset`。
- EPC：`read_epc_table`、`read_epc_dataset`、`read_phonon_spectrum`、`read_phonon_dos`、
  `read_phonon_thermal`、`read_alpha2f`。
- 通用导出：`render_dataset`、`Dataset`、`ColumnSpec`。

绘图接口为 `plot_bands`、`plot_dos`、`plot_optics`、`plot_pao_bands`、`plot_pao_dos`、
`plot_pao_eps`、`plot_pao_table`、`plot_pao_parameterized`、`plot_epc_table`、
`plot_phonon_spectrum`、`plot_phonon_dos`、`plot_phonon_thermal`、`plot_alpha2f`。
PAO 的 `cond`/`linresp` 参数化绘图先用 `resolve_result_root` 和
`parameterized_cond_targets`/`parameterized_linresp_targets` 取一组文件，再交给
`plot_pao_parameterized`；`detect_pao_plot_kind` 和 `detect_epc_kind` 对应 CLI 的文件类型
自动识别。
读出的数据也可以直接访问 `rows`/`columns` 自定义绘图：

```python
import matplotlib.pyplot as plt
from ares_tools import read_dos, resolve_data_source

source = resolve_data_source("RUN", prefix="si", kinds=("dos",))
dos = read_dos(source.artifact)
plt.plot(
    [row.energy_ev for row in dos.rows],
    [row.dos_states_per_ev for row in dos.rows],
)
plt.savefig("my_dos.png")
```

## 8. 位置绑定门面类

`AresRun` 和 `ResultReader` 绑定一次运行位置，并使用与 `resolve_data_source` 相同的定位
规则。

### 8.1 `AresRun`

```python
from ares_tools import AresRun

run = AresRun("RUN", prefix="si")
context = run.inspect()  # 与 inspect_run 相同
payload = run.inspect_payload()  # 与 inspect --json 相同
bands = run.results.bands()
```

`AresRun.inspect()` 需要可读报告；`run.results` 返回绑定同一位置的 `ResultReader`，
即使报告缺失也可以按配置/outdir/prefix 或显式文件读取结果。

### 8.2 `ResultReader`

```python
from ares_tools import ResultReader

reader = ResultReader(
    "RUN",
    config="RUN/ares.toml",
    prefix="si",
    outdir="RUN/out",
)
dos = reader.dos()
```

构造参数与 CLI 的 `--dir`、`--config`、`--prefix`、`--outdir` 对应；每个读取方法还接受
`file=`，等价于 CLI 的 `--file`。

| 方法 | 返回 |
| --- | --- |
| `bands(file=None)` | `BandData | EigenData` |
| `dos(file=None)` | `DosData` |
| `pdos(file=None)` | `PdosData` |
| `optics(file=None)` | `OpticsData` |
| `pao(kind, file=None)` | `Dataset` |
| `pao_eps(file=None)` | `PaoEpsData` |
| `pao_table(kind, file=None)` | `PaoTable` |
| `pao_series(kind, component="all", spin=None, label=None)` | `list[tuple[str, Dataset]]` |
| `epc(kind, file=None)` | `Dataset` |
| `epc_table(kind, file=None)` | `EpcTable` |
| `phonon_spectrum(file=None)` | `PhononSpectrumData` |
| `phonon_dos(file=None)` | `PhononDosData` |
| `phonon_thermal(file=None)` | `PhononThermalData` |
| `alpha2f(file=None)` | `Alpha2fData` |

`pao_series("cond")`/`pao_series("linresp")` 使用输入配置推导参数化文件集合，返回可直接
传给 `plot_pao_parameterized` 的 `(label, Dataset)` 列表；其他 PAO kind 用 `pao()`。

```python
from ares_tools import ResultReader, plot_pao_parameterized

reader = ResultReader("RUN", prefix="workflow")
plot_pao_parameterized("cond", reader.pao_series("cond"), "cond.png")
```

PAO 和 EPC 结果：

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

## 9. 其他顶层接口

包顶层导出这些接口，配置生成函数返回的字典可以直接交给 `AresInput.from_document`：

```python
from ares_tools import (
    AresInput,
    AresRun,
    ColumnSpec,
    Dataset,
    EpcInput,
    EPC_FIXED_FILES,
    EPC_KIND_ARTIFACTS,
    EPC_PLOT_KINDS,
    KPOINT_MODES,
    PAO_ALL_PLOT_KINDS,
    PAO_KIND_ARTIFACTS,
    PAO_PARAMETERIZED_PLOT_KINDS,
    __version__,
    align_z,
    apply_fragment,
    ase_auto_path,
    bands_to_dataset,
    bands_to_wide_dataset,
    build_derived_config,
    build_fragment,
    build_init_config,
    build_pao_config,
    check_config,
    derive_config,
    detect_epc_kind,
    detect_pao_plot_kind,
    dos_to_dataset,
    dos_to_wide_dataset,
    filter_bands,
    fix_atoms,
    generate_pao_config,
    inspect_payload,
    inspect_run,
    main,
    optics_to_dataset,
    parameterized_cond_targets,
    parameterized_linresp_targets,
    parse_explicit_points,
    parse_generators,
    parse_manual_path,
    plot_alpha2f,
    plot_bands,
    plot_dos,
    plot_epc_table,
    plot_optics,
    plot_pao_bands,
    plot_pao_dos,
    plot_pao_eps,
    plot_pao_parameterized,
    plot_pao_table,
    plot_phonon_dos,
    plot_phonon_spectrum,
    plot_phonon_thermal,
    read_alpha2f,
    read_bands,
    read_dos,
    read_epc_dataset,
    read_epc_table,
    read_explicit_points,
    read_manual_path,
    read_optics,
    read_pao_dataset,
    read_pao_eps,
    read_pao_table,
    read_pdos,
    read_phonon_dos,
    read_phonon_spectrum,
    read_phonon_thermal,
    ResultReader,
    read_structure,
    render_dataset,
    render_fragment,
    render_structure,
    resolve_data_source,
    resolve_result_root,
    run_menu,
    supercell,
    vacuum,
    write_init_config,
    write_structure,
)
```

`build_init_config`、`build_derived_config`（返回文档和提示）、`build_pao_config` 只返回
字典，不写文件；对应的对象可以通过 `AresInput.from_document` 包装。
`write_init_config`、`derive_config`、`generate_pao_config` 直接写文件并保留覆盖保护，默认带字段注释，
可用 `comments=False` 写出纯 TOML；
`apply_fragment` 对应 `config apply`，`inspect_payload` 对应 `inspect --json`，`run_menu`
调用交互菜单。k 点接口为 `build_fragment`/`render_fragment`/`ase_auto_path` 及路径解析
函数。结构编辑仍用 `read_structure`、`supercell`、`write_structure` 等函数，命令行入口
仍可从 Python 调用：

```python
from ares_tools import main, read_structure, supercell, write_structure

write_structure(supercell(read_structure("ares.cell"), (2, 2, 1)), "super.cell")
exit_code = main(["inspect", "--dir", "RUN"])
```

## 10. 按功能查找导入入口

| CLI 功能 | Python 导入入口 |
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

### 10.1 结构、运行和配置

```python
from ares_tools import inspect_payload, inspect_run, read_structure, supercell, write_structure

run = inspect_run("RUN")
payload = inspect_payload(run)
structure = read_structure("ares.cell")
write_structure(supercell(structure, (2, 2, 1)), "super.cell")
```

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

### 10.2 k 点

```python
from pathlib import Path
from ares_tools import KPOINT_MODES, ase_auto_path, build_fragment, render_fragment

fragment = build_fragment("automatic", grid=(4, 4, 4))
Path("kpoints.toml").write_text(render_fragment(fragment), encoding="utf-8")
```

```python
from ares_tools import ase_auto_path, build_fragment, read_structure

nodes, notes = ase_auto_path(read_structure("ares.cell"), pbc=(1, 1, 0))
fragment = build_fragment("line", path=nodes, npoints=20)
```

### 10.3 交互菜单

```python
from ares_tools import run_menu

run_menu()
```

### 10.4 结果数据和模块级导入

```python
from ares_tools import (
    bands_to_dataset,
    read_alpha2f,
    read_bands,
    read_dos,
    read_epc_table,
    read_optics,
    read_pao_eps,
    read_pao_table,
    read_pdos,
    read_phonon_dos,
    read_phonon_spectrum,
    read_phonon_thermal,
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

`read_bands` 也支持读取 eigen 表；`read_epc_dataset` 返回通用 `Dataset`。
`detect_pao_plot_kind` 和 `detect_epc_kind` 用于按文件内容识别绘图类型。

```python
from ares_tools.results import bands, dos, optics, pao, epc
from ares_tools.plotting import plot_bands, plot_dos, plot_optics, plot_pao_table, plot_epc_table

bands_data = bands.read("RUN/si.bands.dat")
dataset = bands.to_dataset(bands_data)
```

开发环境、模块边界和测试要求见 [DEVELOPMENT.md](../../DEVELOPMENT.md)；代码规范见
[CODING_STANDARDS.md](CODING_STANDARDS.md)；项目规范和发布规则见
[PROJECT_STANDARDS.md](PROJECT_STANDARDS.md)。
