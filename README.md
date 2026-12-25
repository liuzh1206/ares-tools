# ares-tools

[![PyPI](https://img.shields.io/pypi/v/ares-tools)](https://pypi.org/project/ares-tools/)
[![Python](https://img.shields.io/pypi/pyversions/ares-tools)](https://pypi.org/project/ares-tools/)
[![CI](https://img.shields.io/github/actions/workflow/status/liuzh1206/ares-tools/ci.yml?branch=main)](https://github.com/liuzh1206/ares-tools/actions/workflows/ci.yml)
[![License](https://img.shields.io/github/license/liuzh1206/ares-tools)](LICENSE)

[PyPI](https://pypi.org/project/ares-tools/) · [GitHub](https://github.com/liuzh1206/ares-tools) ·
[使用指南](docs/guides/USAGE.md) · [问题反馈](https://github.com/liuzh1206/ares-tools/issues)

这个包处理 ARES 的输入和输出：生成、检查、合并 `ares.toml`，生成 k 点，读写和编辑
`ares.cell`，检查运行目录，提取能带和 DOS/PDOS 数据，以及画基础图。它不运行 ARES，也不从
`.log` 里读科学数据。

## 0.3.0 主要变化

- 新增独立的 `nscf` 输入生成入口，支持直接 k 点和 optics；`config derive` 已移除。
- 新增 PAO `projection`、`uv`、`properties` 三阶段输入生成，properties 菜单可按功能设置
  参数，并自动补入 ARES 默认值。
- 交互菜单增加生成前确认、warning 预检、字段状态颜色和长诊断续行对齐。

## 安装

需要 Python 3.11 或更高版本。安装时会一并装上 `numpy`、`toml`、`ase` 和 `matplotlib`。

```bash
python -m pip install ares-tools
```

## 使用

### 命令行

几个常用命令：

```bash
# 检查运行目录
arestools inspect --dir RUN

# 从 ares.cell 生成 SCF 输入
arestools config init --task scf --kpoints automatic --grid 4 4 4 -o ares.toml

# 从已有 SCF 输入生成固定势任务输入
arestools nscf --from scf.toml --task bands \
  --kpoints line --path "G:0,0,0;X:0.5,0,0" --npoints 20 -o bands.toml

# 编辑结构
arestools structure vacuum ares.cell -o slab.cell --thickness 15 --axis c

# 生成 k 点
arestools kpoints generate --mode automatic --grid 4 4 4 -o kpoints.toml

# 提取结果
arestools bands extract --dir RUN --format csv -o bands.csv
arestools dos plot --dir RUN -o dos.png
```

二维材料通常把 c 轴留作真空方向。line 路径的 PBC（periodic boundary conditions）是 a/b/c
三个晶格方向的周期开关：`1` 表示周期，`0` 表示隔离；2D 片层用 `1 1 0`，1D 链用 `1 0 0`，
3D 用 `1 1 1`（默认 `1 1 1`）。例如：

```bash
arestools kpoints generate --mode line --npoints 20 \
  --auto-path --structure slab.cell --pbc 1 1 0 -o kpoints.toml
```

自动路径通过 ASE `Cell.bandpath(pbc=...)` 生成默认高对称路径；如果 ASE 返回多段，只使用第一
段并打印 warning，其余段用 `--path` 手动提供。

结果默认写到 stdout；`-o FILE` 写文件，覆盖已有文件要加 `--force`。完整参数和其他示例见
[使用指南](docs/guides/USAGE.md)。

### 交互菜单

```bash
arestools
```

在交互终端直接运行 `arestools` 进入菜单。菜单第一项是 `SCF/relax input generation`，
第二项是 `NSCF input generation`，后面依次是 `Structure editing`、`Run inspection`、
Bands、DOS/PDOS、配置检查/应用、PAO、Help 和 Version。

各菜单表单都会在顶部显示 `Current settings`，命令失败时保留设置并留在当前表单；
命令预览以 `>>>` 开头，错误以 `!!! ERROR` 开头，warning 以 `*** WARNING` 开头；
菜单校验错误和各 CLI 错误的 `HINT` 会指出应进入的菜单编号；交互终端下超长
`ERROR`/`WARNING`/`HINT` 会按词换行，续行与消息正文对齐；
交互终端下用基础 ANSI 颜色给整行上色：必填未设置字段为红色、用户设置后为绿色，
默认字段不染色，摘要值同步。SCF/relax、NSCF 和 PAO 生成前会确认；有 warning 时默认
`[y/N]`，无 warning 时默认 `[Y/n]`，warning 不阻止生成。下一次执行会替换上一次的命令和错误。
`NSCF input generation` 用 Calculation 选择 nscf/bands/dos/pdos/optics，K-points 直接
设置 mode 和参数（片段文件是补充入口），并保留 Output、NBND、PAO 附加和 optics 设置。
XC and hybrid functional 的泛函/backend 等枚举使用编号选项。
`SCF/relax input generation` 会保留已设置的 Task、Structure、K-points、Advanced 和 Output，
最后统一生成并退出。Output path 和 Overwrite output 是两项，摘要会显示
`Overwrite = yes/no`。选项可以写数字或唯一前缀；必填未设置字段为红色、设置后为绿色，
业务命令执行成功后退出菜单。完整说明见[使用指南](docs/guides/USAGE.md)。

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

`projection`、`uv`、`properties` 分别对应投影、U/V 迭代求解和性质计算；PAO 参数
通过直接选项设置。`properties` 菜单的 `Function parameters` 可设置 DOS、光学、输运、
拓扑、电导和掺杂等参数；未显式设置的选中功能基础参数会按 ARES 默认值写入输入文件。
`properties` 必须读取已有
`calculation = pao`、`pao_mode = run` 的投影输入，并只生成独立 `ares-pao` 的
性质输入；主程序 `ares` 不再承担投影之后的性质计算。可直接设置 `--pao-hk`、`--pao-dos`、
`--pao-optics`、`--pao-transport`、`--pao-bands`、`--pao-topology` 等任务，以及
`--pao-dos-grid`、`--pao-dos-energy`、`--pao-optics-grid` 等参数。

### Python 导入（import）

包顶层提供这些入口：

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

也可以在 Python 里调用命令行入口：

```python
from ares_tools import main

exit_code = main(["inspect", "--dir", "RUN"])
```

`main(argv)` 和 `arestools` 使用同一套参数解析，返回退出码，不会直接退出 Python 进程；
调用方决定是否把它交给 `sys.exit`。`write_structure(..., force=True)` 才覆盖已有文件。

## 功能

- `inspect`：读取 ARES 运行报告和输入配置，检查任务状态、产物、k 点和带数。
- `config init`、`config check`、`config apply`：生成、检查和合并 ARES 输入。
  `vc-relax` 支持 `--cell-dofree`。
- `nscf`：从 SCF 生成 `nscf`/`bands`/`dos`/`pdos`/`optics` 输入；k 点和 optics 都可直接
  生成，片段文件是补充入口；`nscf` 支持附加 PAO。
- `pao projection`、`pao uv`、`pao properties`：分别生成 PAO 投影、U/V 迭代求解和
  `ares-pao` 性质计算输入；`properties` 读取投影输入，菜单支持按功能设置参数并补入
  ARES 默认值。
- `structure`：扩胞、固定原子、加真空层（默认 c 轴，可用 `--axis` 选 a/b/c）、二维材料沿 z
  居中，并写回 `ares.cell`。菜单表单默认输出分别为 `supercell.cell`、`fix.cell`、
  `vacuum.cell`、`center.cell`。
- `kpoints generate`：支持 `gamma`、`automatic`、`spacing`、`reduced`、`explicit`、`line`，
  以及 ASE 自动路径。
- `bands`、`dos` 子命令：提取能带、总 DOS 和 PDOS，导出 CSV/TSV/JSON 或绘图。
- 交互菜单：常用操作都可以从编号菜单执行。
- 结果导出支持 CSV、TSV、JSON；图片支持 PNG、PDF、SVG。

当前不运行 ARES/DFT，不提交作业，也不解析 `.log` 获取科学数据；未实现范围见
[使用指南](docs/guides/USAGE.md)。

## 文档

- [使用指南](docs/guides/USAGE.md)
- [发布与兼容说明](docs/guides/RELEASE_AND_COMPATIBILITY.md)
- [设计与任务文档](docs/README.md)

## 开发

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

## 许可证

MIT，见 [LICENSE](LICENSE)。
