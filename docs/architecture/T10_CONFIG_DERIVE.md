# T10-CONFIG_DERIVE 设计

- 状态：已完成（R2）
- 任务：`T10-CONFIG_DERIVE`
- 依据：[总体设计](ARES_TOOLS_DESIGN.md)第 5.4/6.2 节、[软件架构](SOFTWARE_ARCHITECTURE.md)第 6.2 节、
  [任务拆分](TASKS.md)
- 范围：从任意既有 ARES 输入派生 `scf`/`relax`/`vc-relax`/`md` 和
  `nscf`/`bands`/`dos`/`pdos`/`optics`；PAO 目标由 T23 扩展；Wannier 不作为目标
- 非目标：运行 ARES、完整科学校验、固定势任务绕过匹配 SCF、自动选择赝势/泛函/空带数，
  以及 Wannier 目标；PAO 目标见 T23

> 2026-12-25（T25-NSCF_INPUT）：`config derive` CLI 和菜单入口已删除。本文档记录的
> `build_derived_config`/`derive_config` 规则继续作为 `nscf` 和 PAO 输入生成的内部实现；
> 公开的固定势入口改为 `nscf --task nscf|bands|dos|pdos|optics`。
>
> 后续基础设置更新：派生目标补齐 `[SYS]` 基础默认、`[ELEC]` 默认、`[SYMMET]` 默认（源显式值优先；缺失时非 hybrid 为 true）、目标任务 `[OUT]` 基础、`optics` 的 `[OPT]` 默认和 `relax`/`vc-relax` 的 `[ION]`/`[LATT]` 默认；固定势任务移除源 `[CTRL]` 的 `FORCES`/`STRESS`。PAO 目标不写 `[OUT]`；带 PAO 的电子任务确保不显式禁用 ARES 组装需要的 WFC/eigen（SCF/relax/vc-relax 还包括 RHO）。

## 1. 任务分类

| 类别 | 目标任务 | 源配置与参数规则 |
| --- | --- | --- |
| 自包含 | `scf`/`relax`/`vc-relax`/`md` | 源可为任意 ARES 输入（如 `relax` 源派生 `scf` 目标）；允许显式覆盖结构、物种映射、赝势目录、XC、nspin、cutoff、FFT grid |
| 固定势 | `nscf`/`bands`/`dos`/`pdos`/`optics`（PAO 由 T23 扩展） | 源必须为 SCF（缺少 `CALC` 视为 ARES 默认 `scf`）；不得覆盖结构/赝势/XC/nspin/cutoff/FFT grid |

固定势目标继续遵守既有匹配 SCF 源规则；不自动增大 `NBND`，不自动写 `POTSRC` 之外的
源态参数。`Wannier` 不是本命令目标；`PAO` 目标由 T23 扩展。

## 2. CLI

```text
arestools config derive [--from SOURCE_TOML]
                        --task scf|relax|vc-relax|md|nscf|bands|dos|pdos|optics|pao
                        [--structure FILE]
                        [--species LABEL:PSEUDO ...]
                        [--pseudo-dir DIR]
                        [--input-dft VALUE] [--xc-backend builtin|libxc]
                        [--nspin 1|2|4]
                        [--ecut VALUE] [--erho VALUE]
                        [--fft-grid N1 N2 N3]
                        [--cell-dofree all|x|y|z|xy|xz|yz|xyz|shape|volume|2dxy]
                        [--kpoints FILE] [--nbnd N]
                        [--optics-file FILE]
                        [--optics-omega-max HA] [--optics-npoints N]
                        [--optics-broadening HA]
                        [--pao-basis auto|upf|generated] [--pao-threshold V]
                        [--pao-shift projector|overlap|none] [--pao-nspinor 1|2]
                        [--pao-interp] [--pao-acbn0] [--pao-eacbn0]
                        [--pao-acbn0-max-iter N] [--pao-acbn0-restart off|save|load]
                        [--pao-acbn0-restart-dir DIR] [--pao-eacbn0-v-cutoff A]
                        [--pao-eacbn0-pairs FILE] [--pao-hubbard-card]
                        [--attach-pao]
                        [-o|--output FILE] [--force]
```

- 输入默认顺序：当前目录 `scf.toml`，否则 `ares.toml`；默认输入和显式 `--from` 都按
  目标类别校验：固定势目标必须为 SCF，自包含目标可为任意计算类型。
- 输出默认当前目录 `<task>.toml`；`--force` 才允许覆盖已有输出；`-o -` 不支持。
- `--kpoints FILE` 是只含一个 `[KPTS]`（或规范小写 `[kpoints]`）节的 TOML 片段文件。
- `--optics-file FILE` 是只含一个 `[OPT]`（或规范小写 `[optics]`）节的 TOML 片段文件。
- `--optics-file` 仅适用于 `--task optics`；直接光学参数也仅适用于该任务，并与 fragment 互斥。
- `--nbnd`、`--kpoints` 适用于所有目标任务；固定势目标对源态覆盖选项直接拒绝。
- `--cell-dofree` 只适用于 `vc-relax` 目标任务，覆盖目标 `[LATT]` 的晶格自由度；
  其他目标任务拒绝。

## 3. 源回读与基础变换

1. 用 `config.load` 回读源配置；接受大写或规范小写名称、布尔 `true`/`false`/`1`/`0` 和数字枚举。
2. 默认逐项复制源配置；未知字段不丢弃。写出前对未知字段列表给出可见警告。
3. 设置目标 `CALC`；固定势目标写 `POTSRC = 2`（file），自包含目标不强制修改
   `POTSRC`。
4. 丢弃源 `[OUT]`，不继承源输出开关；目标按任务写对应的 `[OUT]` 基础（例如 `nscf`
   写 `SAVEEIG = true`、`bands` 写 `SAVEBANDS = true`、`dos`/`pdos` 写 `SAVEDOS = true`、
   `optics` 写 `SAVEOPTICS = true` 且不写 `SAVEEIG`）。若源有非空 `[OUT]`，发出
   “未继承”警告。带 PAO 的 SCF/NSCF/relax/vc-relax 显式保留 ARES 组装所需的
   `SAVEWFC`/`SAVEEIG`（SCF/relax/vc-relax 还包括 `SAVERHO`）；PAO 目标本身不写 `[OUT]`。
5. 补齐基本输入设置：`[SYS]` 的 `ECUT`/`ERHO`/`NBND`/`OCC`/`SMEAR`/`DEGAUSS`、`[ELEC]`
   的 `CONV`/`MAXSCF`/`BETA`、`[SYMMET]` 的 `use_symmetry`；源已显式给出的值优先，缺失时
   才补。非 hybrid 缺省 `SYMM = true`，hybrid 缺省 `false`。同时补齐任务默认：`relax`/
   `vc-relax` 的 `[ION]`/`[LATT]`、`optics` 的 `[OPT]` 默认（ARES 默认的 `omega_max`/
   `npoints`/`broadening`）；固定势目标移除源 `[CTRL]` 的 `FORCES`/`STRESS`（ARES 不接受）。
6. `--nbnd` 只在显式给出时覆盖 `NBND`；未给出时沿用源值或 ARES 默认。固定势目标未显式
   给出 `--nbnd` 时警告“检查空带数”，不自动增大。
7. 目标中的文件路径以输出 TOML 所在目录为基准重写：
   - `STRUCT`、`PPDIR`、`VPAIRS`；源相对路径按源 TOML 所在目录解析；
   - 显式 `--structure`/`--pseudo-dir` 路径按当前目录解析；
   - `PREFIX`、`OUTDIR` 是字符串值，按源值复制（不解释为输入文件路径）。
8. 固定势目标的源 `CALC` 不是 `scf` 时报错，提示重新生成并运行 SCF；缺少 `CALC` 按 ARES
   默认 `scf` 处理。自包含目标允许任意 `CALC`，例如 `relax` 源改派为 `scf` 目标。

源中的 `[OPT]` 默认复制；目标 `optics` 用 `--optics-file` 片段整体替换，其他目标保留源
`[OPT]`（如果源存在）；目标 `optics` 缺少 `[OPT]` 字段时补 ARES 默认值。源显式 `[SYMMET]`
原样保留；缺失时按非 hybrid 补 `SYMM = true`、hybrid 补 `false`。

## 4. 自包含目标的显式覆盖

允许：

- `--structure`：读取并验证新 `ares.cell`；未同时给 `--species` 时，源物种标签必须与新
  结构一一对应。新结构路径按输出 TOML 重写。
- `--species LABEL:PSEUDO ...`：必须给出完整映射；按目标结构标签校验一一对应。已有的
  同名物种条目保留 `MAG`/`ANGLE`/未知字段，只替换 `PSEUDO`；目标结构新增标签创建新条目。
  未同时给 `--structure` 时，读取源配置中的结构用于校验。
- `--pseudo-dir`：更新 `PPDIR` 并按输出 TOML 重写。
- `--input-dft`/`--xc-backend`：覆盖对应 XC 字段。只覆盖其中一项时保留源的另一项；
  两者都不给时不验证源 XC。组合后沿用 T02 的 `DFT`/`XCBACK` 规则和
  `scan`/`r2scan` 需要 `libxc` 的生成器约束。
- `--nspin`：只接受 1/2/4。
- `--ecut`/`--erho`：有限非负数，单位 Hartree。
- `--fft-grid N1 N2 N3`：三个正整数，写 `NR1`/`NR2`/`NR3`。
- `--nbnd N`：正整数；写 `NBND`。
- `--kpoints FILE`：规范化后整体替换源的 `KPTS`。

覆盖结构或物种时重新校验；不修改源结构。基本范围不通过时直接报错，不猜测替代值。

固定势目标出现 `--structure`、`--species`、`--pseudo-dir`、`--input-dft`、`--xc-backend`、
`--nspin`、`--ecut`、`--erho`、`--fft-grid` 中任一项时直接报错，提示先生成并运行新的
SCF；任务级的 `--kpoints`、`--nbnd`、optics 的 `--optics-file`/直接光学参数和 PAO 直接
参数仍可用。`--task pao` 不允许 `--kpoints` 覆盖。

## 5. k 点与光学片段

- 片段文件只允许一个顶层节；多余节或空片段直接报错。
- `[KPTS]` 片段经词表规范化后使用；字段名、枚举和布尔按生成规则输出。
- `bands`/`nscf` 没有 `--kpoints` 时报错；片段必须给出 `KMODE = 4`（line）或
  `KMODE = 3`（explicit）。`dos`/`pdos`/`optics` 默认复用源 k 点，提供片段时替换；
  自包含目标同理。
- `--optics-file` 片段经规范化后替换 `[OPT]`；不使用片段中的任何输出开关（片段只能含
  `OPT` 节）。目标不继承源 `[OUT]`；`optics` 写本任务输出基础，但不写 `SAVEEIG`。
- 直接参数 `--optics-omega-max`/`--optics-npoints`/`--optics-broadening` 使用 Hartree；
  只覆盖对应字段并保留源 `[OPT]` 的其他字段，三个参数可任意组合；与 `--optics-file`
  互斥。旧 `omega_max_ev`/`broadening_ev` 字段明确拒绝。

## 6. 输出、警告和安全

- 目标文件使用大写名称、数字枚举和 `true`/`false`；已知节和源未知字段都保留。
- PAO 目标要求源 SCF 未显式禁用 WFC/eigen；PAO 目标或 NSCF 附加路径拒绝源
  `disk_io="none"`；NSCF 附加不继承源 `[OUT]`，但目标输出基础确保 ARES 组装所需的
  `SAVEWFC`/`SAVEEIG` 不被禁用；PAO 目标本身不写 `[OUT]`。
- 默认 `<task>.toml`；已有输出需 `--force`；原子写入；失败不留下半成品。
- 拒绝将输出写到源配置、目标结构、`VPAIRS`、k 点片段或 optics 片段文件上。
- 源配置不被修改；派生文件的所有输入路径从源目录按输出目录重写。
- 警告走 stderr，不改变成功退出码。稳定警告类别：
  - 源未知字段（只读词表未识别）；
  - 源 `[OUT]` 非空且未继承；
  - 固定势目标未显式给 `--nbnd`；
  - 目标 `md`（当前 ARES 不支持，生成模板）。

## 7. 验收与测试矩阵

| 编号 | 验收项 | 证据要求 |
| --- | --- | --- |
| CFD-A1 | 源回读与基础复制 | 大写/小写名称、数字枚举、混合类型 k 点路径、未知字段保留 |
| CFD-A2 | 目标任务变换 | 全部非 Wannier/PAO 目标（PAO 另见 T23）；自包含任意源（如 relax→scf）；固定势源必须 SCF；`CALC`/`POTSRC` 正确 |
| CFD-A3 | 自包含覆盖 | 结构、物种、伪势目录、XC、nspin、cutoff、FFT grid、k 点覆盖及重新校验 |
| CFD-A4 | 固定势约束 | 源态覆盖报错；源非 SCF 报错；任务级 kpoints/nbnd/optics 仍可用 |
| CFD-A5 | 固定势任务细节 | `bands`/`nscf` 缺 k 点报错，但只有 `bands` 限制 line/explicit；DOS/PDOS/optics 默认复用；`NBND` 不自动增大 |
| CFD-A6 | 输出/警告 | 源 `[OUT]` 不继承；无 `SAVEEIG=true`；未知字段/警告；不覆盖源/输入；原子写 |
| CFD-A7 | 质量门/ARES | 完整测试、ruff；生成配置经 ARES `dump-input` 检查（能提供时） |

## 8. 决定

1. 输入默认查找 `scf.toml`、`ares.toml`；固定势目标要求源为 SCF，自包含目标允许任意源；
   输出默认 `<task>.toml`。
2. `--kpoints`/`--optics-file` 是片段文件路径，不是内联 TOML。
3. 自包含目标的 `--species` 是完整映射；匹配标签保留原有逐物种字段。
4. 派生不自动修改 `[SYMMET]`，不自动选择 `PREFIX`/`OUTDIR`/空带数。
5. `optics` 目标保留配置生成能力；`T07` 光学数据提取和 `T08` 光学绘图仍按用户要求跳过。

## 9. R 阶段

| 阶段 | 交付 | 退出条件 |
| --- | --- | --- |
| R0 | 本设计、状态、测试矩阵、开放问题 | 设计冻结（已完成） |
| R1 | `config derive`、覆盖/片段/警告/输出和测试 | 目标测试通过，任务文档同步（已完成） |
| R2 | 契约文档同步、完整检查、验收记录 | 全部验收行有证据，工作树干净（已完成） |
