# ares-tools

[PyPI](https://pypi.org/project/ares-tools/) · [GitHub](https://github.com/liuzh1206/ares-tools)

ARES 的 Python 输入输出与配置工具，提供配置生成/修改、k 点片段、报告检查、结果提取和绘图。

## 功能

- `inspect`：读取 ARES 运行报告和输入配置，检查任务状态、产物、收敛性和 k 点/带数。
- `bands extract` / `bands plot`：读取 `.eigen.dat`、`.bands.dat`，导出 CSV/TSV/JSON 或绘图。
- `dos extract` / `dos plot`：读取总 DOS、PDOS 和自旋数据，导出或绘图。
- `config init`：从 `ares.cell`（或 `--outdir` 中的最终结构）生成 `scf`、`relax`、`vc-relax`、`md` 初始配置；`--kpoints` 可直接写模式或片段文件；默认用 `<元素>.upf` 和当前目录作为赝势目录，并带基础收敛/优化参数和 `OUT` 控制，生成的字段带对齐的英文注释；默认不写 vdW 字段。
- `config derive`：从现有 ARES 配置派生目标任务，固定势任务保留 SCF 源约束。
- `config check`：本地检查 TOML、ARES 名称/枚举、必填字段和任务一致性；不调用 ARES。
- `config apply`：将简单顶层 section 片段合并进已有配置，保留未触及文本；有变化时先备份。
- `kpoints generate`：生成 `gamma`、`automatic`、`spacing`、`reduced`、`explicit`、`line` k 点片段。
  - 手动 line 路径支持标签和坐标。
  - `line --auto-path` 使用 ASE 生成非磁 1D/2D/3D 高对称路径，`--pbc` 显式指定周期方向。
  - `reduced` 写 ARES `KGEN`/`KSHIFT`，由 ARES 运行时做对称性约化。
- 结果导出支持 CSV、TSV、JSON；图片支持 PNG、PDF、SVG。
- 交互菜单：`arestools --menu` 或在 TTY 下直接运行 `arestools`，使用编号菜单执行常用操作；配置初始化会记住分项设置并在最后统一写出。

当前不运行 ARES/DFT，不解析 `.log` 获取科学数据。光学提取/绘图、Wannier/PAO 输入生成暂不在实现范围。

## 安装

需要 Python 3.11 或更高版本。基础安装包含 `numpy`、`toml`、`ase` 和 `matplotlib`。

```bash
python -m pip install ares-tools
```

开发环境：

```bash
python -m pip install -e ".[dev]"
```

## 使用

查看帮助：

```bash
arestools --help
arestools kpoints generate --help
```

### 检查、提取和绘图

```bash
arestools inspect --dir RUN
arestools inspect --dir RUN --json

arestools bands extract --dir RUN --format csv -o bands.csv
arestools bands plot --dir RUN -o bands.png

arestools dos extract --dir RUN --kind pdos --format json -o dos.json
arestools dos plot --dir RUN --kind total -o dos.png
```

结果默认写 stdout；`-o FILE` 写文件。覆盖已有文件需要 `--force`。绘图默认保存，`--show` 用于显式显示。

### 交互菜单

```bash
arestools --menu
# 或在交互终端直接运行：
arestools
```

菜单第一项是 `Input file generation`，其后是运行检查、Bands、DOS/PDOS、配置派生/检查/合并、
Help 和 Version。`Input file generation` 会保留已设置的 Task、Structure、K-points、Advanced
和 Output，最后用 `Generate input file and exit` 统一生成并退出；不需要先运行 `kpoints generate`。

菜单选项可输入数字，也可输入唯一前缀；必填项设置前标注 `(required)`，设置后菜单项显示当前
模式，例如 `3. K-points (automatic)`。摘要中的默认值会显示实际内容并标注 `(default)`，
例如 `Structure = ares.cell (default)`、`Outdir = out (default)`。

选择项会分行显示，用户输入统一从新的一行 `> ` 开始。`Input file generation` 的
`Current settings` 块会固定显示在每个子菜单和每个输入提示上方；其他功能显示各自的
动作上下文块。

菜单输入会立即校验：三数值字段必须恰好三个数，数值、文件路径、生成矩阵和路径文本等
输入不合法会拒绝并重试；重新设置时覆盖旧提示和旧模式参数。

业务命令执行成功（返回码 0）后直接退出菜单；失败或取消时留在菜单，保留已有设置。
Help/Version 执行后仍返回菜单。

### 配置

```bash
arestools config init --task scf --kpoints gamma -o ares.toml
arestools config init --task scf --kpoints automatic --grid 4 4 4 -o ares.toml

arestools config derive --from scf.toml --task bands \
  --kpoints kpoints.toml -o bands.toml

arestools config check ares.toml
arestools config apply --target ares.toml --fragment update.toml --dry-run
arestools config apply --target ares.toml --fragment update.toml --replace
```

`config derive` 默认读取当前目录的 `scf.toml`（否则 `ares.toml`），默认输出 `<task>.toml`；固定势任务要求源配置是 SCF。

### k 点

```bash
arestools kpoints generate --mode automatic --grid 4 4 4

arestools kpoints generate --mode reduced \
  --generators "0,0.125,0.125;0.125,0,0.125;0.125,0.125,0"

arestools kpoints generate --mode line --npoints 20 \
  --path "G:0,0,0;X:0.5,0,0;M:0.5,0.5,0"

arestools kpoints generate --mode line --npoints 20 \
  --auto-path --structure structure.cell --pbc 1 1 0
```

自动路径只在 `line` 模式使用。`--pbc` 默认为 `1 1 1`，2D 可用 `1 1 0`，1D 可用 `1 0 0`。ASE 默认路径包含多段时只采用第一段并输出警告，其他段用 `--path` 手动提供。

### 常用约定

- ARES TOML 接受大写和规范小写名称，枚举可用 ARES 枚举词或数字；生成的片段统一使用大写名称和数字枚举。
- 结果文件按声明的 schema 解析，缺少必需字段/列、坏行或不支持 schema 时明确报错。
- 数据写 stdout 或文件，诊断和 warning 写 stderr。
- 非 TTY 环境不等待输入。
- 配置写入使用备份和原子替换；不读取全局用户配置。

## 开发

```bash
python -m pip install -e ".[dev]"
python -m pytest
ruff check .
ruff format --check .
```

构建和检查发行包：

```bash
python -m build --no-isolation
python -m twine check dist/*
```
