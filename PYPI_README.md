# ares-tools

[![PyPI](https://img.shields.io/pypi/v/ares-tools)](https://pypi.org/project/ares-tools/)
[![Python](https://img.shields.io/pypi/pyversions/ares-tools)](https://pypi.org/project/ares-tools/)
[![CI](https://img.shields.io/github/actions/workflow/status/liuzh1206/ares-tools/ci.yml?branch=main)](https://github.com/liuzh1206/ares-tools/actions/workflows/ci.yml)
[![License](https://img.shields.io/github/license/liuzh1206/ares-tools)](https://github.com/liuzh1206/ares-tools/blob/main/LICENSE)

[使用指南](https://github.com/liuzh1206/ares-tools/blob/main/docs/guides/USAGE.md) ·
[开发文档](https://github.com/liuzh1206/ares-tools/blob/main/DEVELOPMENT.md) ·
[问题反馈](https://github.com/liuzh1206/ares-tools/issues)

这个包处理 ARES 的输入和输出：生成、检查、合并 `ares.toml`，生成 k 点，读写和编辑
`ares.cell`，检查运行目录，提取能带和 DOS/PDOS 数据，以及画能带和 DOS 图。

## 安装

需要 Python 3.11 或更高版本。

```bash
python -m pip install ares-tools
```

## 使用

### 命令行

```bash
# 检查运行目录
arestools inspect --dir RUN

# 生成配置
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
三个方向的周期开关：`1` 表示周期，`0` 表示隔离（默认 `1 1 1`）。常见写法：

- 3D 晶体：`--pbc 1 1 1`
- 2D 片层（c 轴为真空）：`--pbc 1 1 0`
- 1D 链：`--pbc 1 0 0`

例如：

```bash
arestools kpoints generate --mode line --npoints 20 \
  --auto-path --structure slab.cell --pbc 1 1 0 -o kpoints.toml
```

结果默认写到 stdout；`-o FILE` 写文件，覆盖已有文件要加 `--force`。完整参数和更多示例见
[使用指南](https://github.com/liuzh1206/ares-tools/blob/main/docs/guides/USAGE.md)。

### 交互菜单

在交互终端运行：

```bash
arestools
```

会看到编号菜单：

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

结构编辑、运行检查、能带/DOS 提取和绘图、配置检查/合并也用同样的编号表单，按提示设置
需要的项即可。

输入编号进入功能。表单里的字段也有编号，输入编号可以设置或修改；表单里输入 `0` 返回上一层，
`q` 退出。表单顶部的 `Current settings` 会显示已设置的值，默认值带 `(default)`；没填的
必填项显示红色，填好后变绿。选项可以输入数字，也可以输入唯一前缀（例如 `a` 代表
`automatic`）。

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

1. 选 `2. NSCF input generation`。
2. 在 `Calculation` 里选 `nscf`、`bands`、`dos`、`pdos` 或 `optics`，设置
   `Source SCF input`。
3. `bands` 需要把 `K-points` 设成 `line` 或 `explicit`；其他任务可以复用 SCF 网格，也可以
   直接修改。
4. 需要时设置 `NBND`；选 `nscf` 时可以加 PAO，选 optics 时再设置光学参数。
5. 选 `Create input` 并确认。

PAO 用第 8 项生成：先做 projection，再用投影文件做 properties；properties 的
`Function parameters` 可以设置各功能的参数。完整字段说明见
[使用指南](https://github.com/liuzh1206/ares-tools/blob/main/docs/guides/USAGE.md)。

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

### Python 脚本

用 `AresInput` 可以生成、修改 ARES 输入。模板里没有的块会在设置参数时自动创建，写出时
统一使用 ARES 大写名称、数字枚举和布尔值：

```python
from ares_tools import AresInput

cfg = AresInput.from_init(
    task="scf",
    structure_path="ares.cell",
    output_path="ares.toml",
    kpoints_fragment={"mode": "gamma"},
    prefix="si",
)
cfg.set("SYS.ECUT", 60.0)
cfg.set("SYS.DIPOLE.AXIS", "z")
cfg.set("CTRL.STATS.TIMING", "detailed")
cfg.write("ares.toml", force=True)
```

也可以读取已有输入，或用 `from_derived`、`from_pao_properties` 从固定势和 PAO 性质模板
继续修改。完整 API、参数路径和示例见
[Python 输入 API](https://github.com/liuzh1206/ares-tools/blob/main/docs/guides/PYTHON_API.md)。

## 功能

- `inspect`：读取 ARES 运行报告和输入配置，检查任务状态、产物、k 点和带数。
- `config init`、`config check`、`config apply`：生成、检查和合并 ARES 输入；
  `vc-relax` 支持 `--cell-dofree`。
- `nscf`：从 SCF 生成 `nscf`/`bands`/`dos`/`pdos`/`optics` 输入；k 点和 optics 都可直接
  生成，片段文件是补充入口；`nscf` 支持附加 PAO。
- `pao projection`、`pao uv`、`pao properties`：分别生成 PAO 投影、U/V 迭代求解和
  `ares-pao` 性质计算输入；`properties` 读取投影输入，菜单支持按功能设置参数并补入
  ARES 默认值。
- `structure`：扩胞、固定原子、加真空层（默认 c 轴，可用 `--axis` 选 a/b/c）、二维材料沿 z
  居中，并写回 `ares.cell`。菜单默认输出分别为 `supercell.cell`、`fix.cell`、`vacuum.cell`、
  `center.cell`。
- `kpoints generate`：支持 `gamma`、`automatic`、`spacing`、`reduced`、`explicit`、`line`，
  以及 ASE 自动路径。
- `bands`、`dos` 子命令：提取能带、总 DOS 和 PDOS，导出 CSV/TSV/JSON 或绘图。
- 交互菜单：常用操作都在编号菜单里，表单会显示当前设置。
- Python 脚本：`AresInput` 可读取或生成模板，按 ARES 名称改参数，自动补块并写出。
- 结果导出支持 CSV、TSV、JSON；图片支持 PNG、PDF、SVG。

## 文档与支持

- [使用指南](https://github.com/liuzh1206/ares-tools/blob/main/docs/guides/USAGE.md)
- [Python 输入 API](https://github.com/liuzh1206/ares-tools/blob/main/docs/guides/PYTHON_API.md)
- [开发文档](https://github.com/liuzh1206/ares-tools/blob/main/DEVELOPMENT.md)
- [代码规范](https://github.com/liuzh1206/ares-tools/blob/main/docs/guides/CODING_STANDARDS.md)
- [项目规范](https://github.com/liuzh1206/ares-tools/blob/main/docs/guides/PROJECT_STANDARDS.md)
- [发布与兼容说明](https://github.com/liuzh1206/ares-tools/blob/main/docs/guides/RELEASE_AND_COMPATIBILITY.md)
- [问题反馈](https://github.com/liuzh1206/ares-tools/issues)

## 版本变化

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

完整记录见 [GitHub Releases](https://github.com/liuzh1206/ares-tools/releases)。

## 许可证

MIT，见 [LICENSE](https://github.com/liuzh1206/ares-tools/blob/main/LICENSE)。
