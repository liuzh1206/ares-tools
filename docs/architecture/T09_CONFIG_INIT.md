# T09-CONFIG_INIT 设计

- 状态：已完成（R2；后续模板默认值补强）
- 任务：`T09-CONFIG_INIT`
- 依据：[总体设计](ARES_TOOLS_DESIGN.md)第 5.1～5.3 节、
  [软件架构](SOFTWARE_ARCHITECTURE.md)第 5～6 节、[源码架构](SOURCE_ARCHITECTURE.md)、
  [任务拆分](TASKS.md)
- 范围：从 `ares.cell` 生成自包含任务的初始配置：`scf`/`relax`/`vc-relax`/`md`
- 非目标：固定势任务（`nscf`/`bands`/`dos`/`pdos`/`optics`）、Wannier/PAO、完整 ARES
  科学校验、自动选择赝势/泛函/物理参数、运行 ARES
- 用户决定：自旋包含 `NSPIN=1/2/4`、SOC、初始磁化/角度；DFT+U/V 支持物种/原子级和
  `VPAIRS`；vdW 只支持 D3/D3M；hybrid 只传 `DFT`/`XCBACK`，不暴露高级 EXX；
  默认输出 `<task>.toml`（SCF 即 `scf.toml`）、覆盖需 `--force`、路径相对输出 TOML。后续模板补强增加
  SCF/优化基础参数和 `[OUT]` 默认控制，默认不写 vdW 字段；`--species` 省略时使用
  `<LABEL>.upf`，`--pseudo-dir` 默认 `.`；k 点必须通过 `--kpoints` 显式指定，不默认 Gamma；
  `--kpoints` 可直接给模式或片段文件；生成字段带集中维护的英文行尾注释。后续基础设置更新
  让所有输入显式写 `[SYS]` 基础默认字段和 `[SYMMET]`（非 hybrid 默认 true），SCF/relax/
  vc-relax 另写 `FORCES`/`STRESS = true`。

## 1. 固定部分

- 输入结构只读使用 `ares.cell` 或 `--outdir` 中的最终结构，不修改源结构。
- `--structure` 省略时默认当前目录 `ares.cell`；显式 `--outdir` 时从该目录的
  `<prefix>.final.cell` 或 `final.cell` 取最终结构。有多个 `*.final.cell` 且无 `--prefix` 时
  明确报错，不猜选。
- `--species LABEL:PSEUDO` 可选；未给出时使用结构物种标签生成 `<LABEL>.upf` 默认映射。
  显式映射必须与结构物种标签一一对应：缺映射、重复映射、结构外标签都失败。不检查赝势文件
  是否存在，不自动选择其他文件名。
- 生成文件显式写入 `PREFIX`、`OUTDIR`、`STRUCT`、`PPDIR`。
- 默认 `PREFIX` 按 cell 物种顺序和原子数拼接，原子数为 0 的物种跳过；结果为空时必须显式
  `--prefix`。
- 默认 `OUTDIR = "out"`，`--prefix`/`--outdir` 可覆盖；未给 `--outdir` 时使用当前目录的
  `ares.cell`，显式 `--outdir` 时使用其最终结构。
- `--structure` 和 `--pseudo-dir`（默认 `.`）从当前工作目录解析；生成 TOML 中的 `STRUCT`/`PPDIR`
  写为相对输出 TOML 所在目录的路径（跨卷/无法相对表示时写绝对路径）。`--species` 中的
  `PSEUDO` 保持相对 `PPDIR` 的字符串，不自动加路径。
- 默认输出文件为当前目录 `<task>.toml`（SCF 即 `scf.toml`）；`-o/--output` 可覆盖。已有文件默认拒绝覆盖，显式
  `--force` 才替换；原子写入；输出路径解析为源结构文件或 `VPAIRS` 输入文件时拒绝；
  `-o -` 不支持。
- 默认最小节顺序：`[CTRL]`、`[[SPEC]]`、`[SYS]`、`[ADV]`（如需要）、`[SYMMET]`、
  `[ELEC]`、`[ION]`（relax/vc-relax）、`[LATT]`（vc-relax）、`[KPTS]`、`[OUT]`。
- `[SYS]` 默认写 ARES 基础默认字段：`ECUT = 0.0`、`ERHO = 0.0`、`NBND = 0`、`OCC = 0`、
  `SMEAR = 0`、`DEGAUSS = 0.0`；显式 `--ecut`/`--erho`/FFT/XC/自旋等覆盖。`[SYMMET]`
  默认写 `SYMM = true`，显式 hybrid 写 `SYMM = false`。
- `scf`/`relax`/`vc-relax` 显式写 `FORCES = true`、`STRESS = true`（ARES 的对应任务默认）；
  `md` 当前 ARES 不支持，不写力和应力。
- 默认 `CALC`：scf=0、relax=5、vc-relax=6、md=7。
- `--kpoints FILE|MODE` 必填；可直接给 `gamma`/`automatic`/`spacing`/`reduced`/`explicit`/
  `line` 模式和对应采样参数，也可读取一个 `[KPTS]` 片段；不提供 Gamma 或其他默认 k 点。
- 直接模式与 `kpoints generate` 使用相同参数名（如 `--grid`、`--spacing`、`--generators`、
  `--points`、`--shift`、`--path`、`--path-file`、`--npoints`、`--auto-path`、`--pbc`）；
  `--auto-path` 使用 `config init` 已解析的结构。
- 文件不存在或不可读时，错误提示列出可用 k 点模式和直接写法。
- 所有任务写 `[ELEC]`：`CONV = 1.0e-6`、`MAXSCF = 100`、`BETA = 0.7`。
- `relax`/`vc-relax` 写 `[ION]`：`IONDYN = bfgs`、`NSTEP = 50`、`ETOTTHR = 1.0e-4`、
  `FTHR = 1.0e-3`；`vc-relax` 另写 `[LATT]`：`CELLDYN = bfgs`、`PRESS = 0.0`、
  `CTHR = 0.5`、`CELLDOF = 0`（all 默认，可用 `--cell-dofree` 覆盖）。
- `[OUT]` 写任务相关基础控制：scf 为 `SAVEWFC`/`SAVERHO`/`SAVEEIG = true`；
  relax/vc-relax 为 `SAVEWFC`/`SAVERHO = false`、`SAVEEIG`/`TRAJ = true`；md 为上述
  四项 `false`。这些值采用 ARES 任务默认，不改写科学行为。
- `md` 生成模板但打印可见警告：当前 ARES 不能运行 md；不修改退出码。
- `--cell-dofree` 仅对 `vc-relax` 生效，默认 `all`；非 vc-relax 目标直接拒绝。
- 除上述任务默认值和用户显式参数外，其余字段仍由 ARES 默认值决定；默认不写 `VDWCORR`。
- 生成配置的字段注释集中维护在 `_FIELD_COMMENTS`，键为 `[SECTION].KEY`；只有字段实际
  生成时才输出注释。`#` 尽量对齐到固定列（第 32 列），过长行至少保留一个空格。该渲染器
  与 `nscf` 派生输出共用；双层数组按项换行。

## 2. CLI

```text
arestools config init --task scf|relax|vc-relax|md
                      [--structure FILE]       # 默认当前 ares.cell；有 --outdir 时取最终结构
                      --kpoints FILE|gamma|automatic|spacing|reduced|explicit|line
                      [--grid NX NY NZ] [--spacing VAL]
                      [--generators TEXT] [--points FILE]
                      [--shift SX SY SZ] [--path TEXT] [--path-file FILE]
                      [--npoints N] [--auto-path] [--pbc PX PY PZ]
                      [--species LABEL:PSEUDO ...]
                      [--pseudo-dir DIR]       # 默认 .
                      [--nspin {1,2,4}]
                      [--lspinorb]
                      [--starting-magnetization LABEL:VALUE ...]
                      [--spin-angle LABEL:ANGLE1:ANGLE2 ...]
                      [--input-dft VALUE]
                      [--xc-backend {builtin,libxc}]
                      [--vdw-correction RECIPE]       # 默认 none；不写字段
                      [--hubbard SPECIES:ORBITAL:U[:J] ...]
                      [--hubbard-atom ATOM:ORBITAL:U[:J] ...]
                      [--dftu-formulation {dudarev,liechtenstein}]
                      [--dftu-projector {atomic,ortho-atomic}]
                      [--v-pairs FILE]
                      [--ecut VALUE] [--erho VALUE]
                      [--fft-grid N1 N2 N3]
                      [--cell-dofree all|x|y|z|xy|xz|yz|xyz|shape|volume|2dxy]
                      [--prefix P] [--outdir DIR]       # 默认 out
                      [-o|--output FILE] [--force]
```

参数中出现的大小写/枚举按项目规则映射到 ARES 大写名称和数字枚举；不把 CLI 的自定义名称
直接写进 TOML。

## 3. 自旋：NSPIN 1/2/4

### 3.1 基本映射

| CLI | 生成 `[SYS]` | 说明 |
| --- | --- | --- |
| `--nspin 1` | `NSPIN = 1` | 标量，默认不写；显式给出才写 |
| `--nspin 2` | `NSPIN = 2` | 共线自旋 |
| `--nspin 4` | `NSPIN = 4` | 非共线；ARES 自动启用 noncolin，不额外写 `NONCOLIN` |
| 未给 `--nspin` | 不写 | 使用 ARES 默认 1 |

### 3.2 磁化初始值与方向

- `--starting-magnetization LABEL:VALUE`：写入对应 `[[SPEC]]` 的 `MAG = VALUE`；要求
  `--nspin 2` 或 `4`，标签必须属于结构物种，值有限；未给时不写，由 ARES 默认 0 处理。
- `--spin-angle LABEL:ANGLE1:ANGLE2`：写入对应 `[[SPEC]]` 的 `ANGLE1`/`ANGLE2`（度）；
  要求 `--nspin 4`，值有限；未给时不写。
- 不在第一版自动推断铁磁/反铁磁；不自动设置 `TOTMAGN`。
- 不自动写 `NONCOLIN`；`NSPIN = 4` 已由 ARES 自动归一为 noncollinear。

### 3.3 SOC

- `--lspinorb`：要求 `--nspin 4`，写入 `LSPINORB = true`；不自动设置磁化。

## 4. XC 与 hybrid 泛函

### 4.1 `--input-dft` / `--xc-backend`

`--input-dft VALUE` 接受三类显式输入，统一交给词表校验和写回：

1. 名称：`pbe`、`pbe0`、`hse`/`hse06`、`b3lyp`、`lda`/`pz`/`sla`、`scan`、`r2scan`；
2. 单个数字编号（按 ARES 的内置/LibXC 编号空间解释）；
3. 有序数字对，例如 `101,130`（LibXC 交换/相关编号，交换在前）。

`--xc-backend {builtin,libxc}` 写入 `XCBACK = 0|1`；未给时不写，由 ARES 默认。

- 数字输入必须与 backend 所属编号空间一致；不一致时词表报错，不猜测。
- `scan`/`r2scan` 显式要求 `--xc-backend libxc`（若未要求，仍由 ARES 检查）。
- hybrid 通过 `--input-dft pbe0|hse06|b3lyp`（或对应数字）选择；不另设功能名。
- 显式选择 hybrid 时写 `[SYMMET] SYMM = false`；非 hybrid 任务写 `SYMM = true`。所需 k 点
  由 `--kpoints` 显式指定，不再假定 Gamma。
- 不生成 `[ADV.EXX]` 的 `q_grid`、`alpha`、`screening_bohr_inv`、收敛/ACE 参数；
  这些由 ARES 默认值决定，需要高级控制时后续显式扩展或手工配置。

## 5. vdW：默认 none，可选 D3/D3M

只生成 ARES 当前的单键 `VDWCORR`（规范字段 `vdw_correction`），不生成旧 `VDW`：

| CLI 名称 | 生成值 |
| --- | --- |
| `none`（默认） | 不写 `VDWCORR` |
| `d3-zero` | `VDWCORR = 2` |
| `d3-zero-atm` | `VDWCORR = 3` |
| `d3-bj` | `VDWCORR = 4` |
| `d3-bj-atm` | `VDWCORR = 5` |
| `d3m-zero` | `VDWCORR = 6` |
| `d3m-zero-atm` | `VDWCORR = 7` |
| `d3m-bj` | `VDWCORR = 8` |
| `d3m-bj-atm` | `VDWCORR = 9` |

- 未给 `--vdw-correction`（或显式给出 `none`）时不写 `VDWCORR`，由 ARES 默认 none；
  D3/D3M 选择仍写对应数字。
- D3/D3M 的阻尼、ATM、版本由 recipe 决定；不额外写 `DFTD3` 字段。
- 不支持 D2：D2 需要逐物种 C6/半径经验参数，本任务不提供 CLI，不生成 `D2C6`/
  `D2RADIUS`；需要 D2 时手工配置或由后续任务扩展。
- 实现时在 `vocabulary` 中补充 recipe 名称到永久编号的映射，生成仍写数字；不改写现有
  旧 `VDW`/新 recipe 的读取行为。
- 不生成旧 `VDW`；若需要与旧输入兼容，由读入/派生路径保留旧值，不以此作为新生成格式。

## 6. DFT+U / DFT+V

使用显式、可重复的条目，不自动从元素/结构推断 U/V：

- `--hubbard SPECIES:ORBITAL:U[:J]`：按物种选择，写入
  `[[ADV.DFTU.UHUBB]]`：
  - `SPECTYPE = "Si"`（或对应物种标签）
  - `ORBITAL = "3d"`（第一版只接受字符串轨道标签，不接受 `[n,l]` CLI 形态）
  - `U = ...`，`J = ...`（Ha；J 缺省 0）
- `--hubbard-atom ATOM:ORBITAL:U[:J]`：按 1-based 原子编号选择，写入
  `ATOMS = [ATOM]`；与物种条目可以同时存在。
- 只要存在任一 Hubbard 条目：
  - 写 `[ADV.DFTU]` 的 `DFTUON = true`；
  - `--dftu-formulation` 可选，写入 `FORM = 0|1`（dudarev/liechtenstein）；
  - `--dftu-projector` 可选，写入 `UTPROJ = 0|1`（atomic/ortho-atomic）；
  - 未给时不写，让 ARES 使用默认。
- `--v-pairs FILE`：要求至少有一个 Hubbard 条目；FILE 必须存在且可读；写入
  `VPAIRS = "相对输出 TOML 的路径"`；第一版不解析 V 文件内容，也不校验其与 Hubbard
  条目的一致性。V 参数单位为 Ha。
- U、J 必须有限且非负；J 不得大于 U；原子编号必须落在结构范围内；物种/标签必须匹配。
- 不写 `STARTING_NS_EIGENVALUE`、`HUBBARD_OCC` 等高级 Hubbard 初值；不自动设置 PAO。

## 7. 生成示例（概念）

自旋 2 + PBE0 + DFT+U + D3(BJ)（仅用于展示字段）：

```toml
[CTRL]
CALC = 0
STRUCT = "ares.cell"
PPDIR = "pot"
PREFIX = "Si2O2"
OUTDIR = "out"
FORCES = true
STRESS = true

[[SPEC]]
LABEL = "Si"
PSEUDO = "Si.UPF"
MAG = 0.2

[[SPEC]]
LABEL = "O"
PSEUDO = "O.UPF"
MAG = 0.4

[SYS]
ECUT = 0.0
ERHO = 0.0
NBND = 0
OCC = 0
SMEAR = 0
DEGAUSS = 0.0
NSPIN = 2
DFT = 2
VDWCORR = 4

[ADV.DFTU]
DFTUON = true

[[ADV.DFTU.UHUBB]]
SPECTYPE = "Si"
ORBITAL = "3d"
U = 0.35
J = 0.05

[SYMMET]
SYMM = false

[ELEC]
CONV = 1.0e-6
MAXSCF = 100
BETA = 0.7

[KPTS]
KMODE = 0

[OUT]
SAVEWFC = true
SAVERHO = true
SAVEEIG = true
```

## 8. 已确认

1. 自旋：`--nspin 1|2|4`、`--lspinorb`、`--starting-magnetization`、`--spin-angle`。
2. DFT+U/V：物种/原子级 Hubbard、`--v-pairs`、`--dftu-formulation`、
   `--dftu-projector`。
3. vdW：默认不写 `VDWCORR`；可选 D3/D3M recipe；不支持 D2 C6/半径参数。
4. hybrid：只提供 `--input-dft`/`--xc-backend`；不暴露 `[ADV.EXX]` 高级参数。
5. 输出：默认 `<task>.toml` + `--force`；`STRUCT`/`PPDIR` 相对输出 TOML。
6. 模板补强：SCF/优化基础参数和 `[OUT]` 默认控制显式写入；默认不写 vdW 字段。
7. 基础设置：所有任务显式写 `[SYS]` 默认字段和 `[SYMMET]`（非 hybrid 为 true）；
   SCF/relax/vc-relax 写 `FORCES`/`STRESS = true`。

## 9. R 阶段

| 阶段 | 交付 | 退出条件 |
| --- | --- | --- |
| R0 | 本设计、CLI、生成/路径/安全契约和测试计划 | 已完成（用户已确认设置范围） |
| R1 | `config init`、配置生成、校验、测试和真实使用验证 | 目标测试通过，任务文档同步（已完成） |
| R2 | 契约文档同步、完整检查、验收记录 | 全部验收行有证据，工作树干净（已完成） |
