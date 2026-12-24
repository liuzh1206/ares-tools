# ares-tools

[GitHub](https://github.com/liuzh1206/ares-tools)

ARES 的 Python 输入输出与配置工具：配置生成与修改、k 点片段、运行报告检查、结果提取和绘图。

## 功能

- `inspect`：读取 ARES 运行报告和配置，检查状态、产物、k 点和带数。
- `bands extract` / `bands plot`：提取能带/本征值并导出或绘图。
- `dos extract` / `dos plot`：提取总 DOS/PDOS 并导出或绘图。
- `config init`：从 `ares.cell`（或 `--outdir` 中的最终结构）生成 `scf`、`relax`、`vc-relax`、`md` 初始配置；`--kpoints` 可直接写模式或片段文件；默认用 `<元素>.upf` 和当前目录作为赝势目录，并带基础收敛/优化参数和 `OUT` 控制，生成的字段带对齐的英文注释；默认不写 vdW 字段。
- `config derive`：从现有 ARES 配置派生目标任务，固定势任务保留 SCF 源约束；optics 支持片段或直接 Hartree 参数；PAO 支持投影和 ACBN0/EACBN0 迭代输入。
- `config check`：本地检查 TOML、ARES 名称/枚举、必填字段和任务一致性。
- `config apply`：将简单 section 片段合并进已有配置，保留未触及文本并备份。
- `structure`：扩胞、按方向组合固定原子、加真空层、二维材料 z 居中，并写回 `ares.cell`。
- `kpoints generate`：生成 `gamma`/`automatic`/`spacing`/`reduced`/`explicit`/`line` k 点片段；`line --auto-path` 使用 ASE 生成 1D/2D/3D 高对称路径。
- 交互菜单：`arestools --menu` 或在 TTY 下直接运行 `arestools`；`Input file generation`、
  `Structure editing` 等编号菜单可直接执行常用操作。

支持 CSV/TSV/JSON 导出，以及 PNG/PDF/SVG 绘图。工具不运行 ARES，不解析 `.log` 获取科学数据；光学提取/绘图、PAO 性质计算等暂未实现。

## 简单使用

安装：

```bash
python -m pip install ares-tools
```

交互菜单：

```bash
arestools --menu
```

检查运行：

```bash
arestools inspect --dir RUN
arestools inspect --dir RUN --json
```

提取和绘图：

```bash
arestools bands extract --dir RUN --format csv -o bands.csv
arestools bands plot --dir RUN -o bands.png

arestools dos extract --dir RUN --kind pdos --format json -o dos.json
arestools dos plot --dir RUN --kind total -o dos.png
```

PAO 投影：

```bash
arestools config derive --from scf.toml --task pao --pao-interp -o pao.toml
arestools config derive --from scf.toml --task nscf \
  --kpoints kpoints.toml --attach-pao --pao-interp -o nscf-pao.toml
arestools config derive --from scf.toml --task pao \
  --pao-acbn0 --pao-eacbn0 --pao-eacbn0-v-cutoff 2.6 -o pao-uv.toml
```

结构：

```bash
arestools structure supercell ares.cell -o super.cell --repeat 2 2 1
arestools structure fix ares.cell -o fixed.cell --atoms 1-3,5 --axes xz
arestools structure vacuum ares.cell -o slab.cell --thickness 15
arestools structure align-z ares.cell -o centered.cell
```

配置：

```bash
arestools config init --task scf --kpoints gamma -o ares.toml
arestools config init --task scf --kpoints automatic --grid 4 4 4 -o ares.toml

arestools config derive --from scf.toml --task bands \
  --kpoints kpoints.toml -o bands.toml

arestools config check ares.toml
arestools config apply --target ares.toml --fragment update.toml --replace
```

k 点：

```bash
arestools kpoints generate --mode automatic --grid 4 4 4

arestools kpoints generate --mode reduced \
  --generators "0,0.125,0.125;0.125,0,0.125;0.125,0.125,0"

arestools kpoints generate --mode line --npoints 20 \
  --path "G:0,0,0;X:0.5,0,0;M:0.5,0.5,0"

arestools kpoints generate --mode line --npoints 20 \
  --auto-path --structure structure.cell --pbc 1 1 0
```

`--pbc` 默认 `1 1 1`，2D 可用 `1 1 0`，1D 可用 `1 0 0`。输出文件默认拒绝覆盖，覆盖已有文件需要 `--force`。
