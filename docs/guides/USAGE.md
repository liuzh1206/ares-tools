# 使用指南

`ares-tools`（命令 `arestools`）是 [ARES](https://ares-docs.mzq.cn/) 的输入/输出工具，
处理 ARES 输入/输出文件：生成配置、检查/合并配置、生成 k 点片段、读取运行报告、提取结果
数据和绘图。ARES 本身的安装、输入格式和运行方式见 [ARES 官网](https://ares-docs.mzq.cn/)。

## 安装

需要 Python 3.10 或更高版本。基础安装会带上 ASE 和 matplotlib：

```bash
python -m pip install ares-tools
```

开发环境和贡献流程见 [DEVELOPMENT.md](../../DEVELOPMENT.md)。

## 快速开始

### 查看运行

```bash
arestools inspect --dir RUN
arestools inspect --dir RUN --json
```

`inspect` 读取 `<outdir>/<prefix>.json` 和输入配置，报告状态、产物和 k 点/带数；
不存在的产物显示为缺失，不扫描目录猜测。

### 提取与绘图

```bash
arestools bands extract --dir RUN --format csv -o bands.csv
arestools bands extract --dir RUN --wide --format csv -o bands_wide.csv
arestools bands extract --dir RUN --wide --format dat -o bands_wide.dat
arestools bands plot --dir RUN -o bands.png
arestools bands plot --dir RUN --energy-window -5 5 -o bands_zoom.png
arestools dos extract --dir RUN --format json -o dos.json
arestools dos extract --dir RUN --wide --format csv -o dos_wide.csv
arestools dos extract --dir RUN --wide --format dat -o dos_wide.dat
arestools dos plot --dir RUN --kind pdos -o pdos.png
arestools optics extract --dir RUN --format csv -o optics.csv
arestools optics extract --dir RUN --format dat -o optics.dat
arestools optics plot --dir RUN -o optics.png
arestools pao extract --dir RUN --kind eps --format csv -o pao_eps.csv
arestools pao extract --dir RUN --kind eps --format dat -o pao_eps.dat
arestools pao extract --dir RUN --kind eps --kind sigma --format csv -o pao_out/
arestools pao plot --dir RUN --kind eps -o pao_eps.png
arestools pao plot --file workflow.pao.sigma_dc.dat --kind sigma-dc \
  --column sigma_xx --temperature 300 -o pao_sigma_dc.png
arestools epc extract --dir RUN --kind alpha2f --format csv -o alpha2f.csv
arestools epc extract --dir RUN --kind alpha2f --format dat -o alpha2f.dat
arestools epc extract --dir RUN --kind alpha2f --kind total-lambda -o epc_out/
arestools epc plot --dir RUN --kind alpha2f -o alpha2f.png
```

生成 ARES-EPC 控制输入：

```bash
arestools epc input --from scf.toml --calc-type elph \
  --qmesh 2 2 2 --kmesh 4 4 4 -o elph.in

arestools epc input --calc-type superconductor \
  --set scAlpha2FFile=elph_alpha2f.dat \
  --set scLambdaTotalFile=elph_total_lambda.yaml -o superconduct.in
```

`phonon`/`elph` 需要 `--from` 源 ARES TOML，生成的输入把 `structFile` 指向该源并写
`dftCode = "ares"`；`superconductor` 不使用源。默认输出分别是 `phonon.in`、`elph.in`
和 `superconduct.in`，默认 `calcType` 是 `phonon`。`structFile` 相对输出文件所在目录；
ARES-EPC 从进程工作目录解析该路径，因此通常在输出目录启动 ARES-EPC，或保持该相对路径
有效。`--set KEY=VALUE` 可设置 ARES-EPC 的其他注册键；`--dry-run` 只检查不写入。

生成器会写入常用默认设置，并默认打开常用后处理功能；显式设置优先，`--set KEY=false` 可以
关闭某个默认功能。对角方法的 `qMeshFine` 需要显式设置，热力学和 DOS 才会生效。

当前生成和修改的输入使用 ARES-EPC v1.0.0 的键名和默认值；旧版键名（如 `tempRange`、
`dosRange`、`elphNumBands`、`elphTemperature` 或带 `MB` 的内存键）会被明确拒绝，
需要改成对应的当前键名。超导结果 `sc_mad_tc.yaml`/`sc_mcmillan_tc.yaml` 的文件名不变，
工具按文件内的 `method` 区分 MAD 和 McMillan。

这里生成的是 ARES-EPC 的原生控制输入文件；从 `phonon.in`/`elph.in` 生成
`SUPERCELL.*/DISP.*/ares.toml` 等超胞、位移 ARES 输入是 ARES-EPC preprocess 的职责，
本工具不执行这一步。

结果默认写 stdout；`-o FILE` 写文件。`--format dat` 省略 `-o` 时按
`<prefix>.arestools.<kind>.dat` 写文件，双自旋拆成 `.up.dat`/`.down.dat`；覆盖已有输出
需要 `--force`。图片支持 PNG/PDF/SVG，无显示环境默认使用 Agg；`--show` 显式显示。

所有图片使用统一科研风格：白底、衬线字体、无网格、无图例边框，各绘图命令支持
`--figsize`、`--dpi`（默认 300）与 `--title`，坐标轴均使用四边向内的主/次刻度。单自旋能带
使用黑色线条，自旋极化时 spin 1 黑色、spin 2 红色，两个自旋通道画在同一张图中并附 spin
图例；声子色散图所有模式使用同一种颜色。

`optics plot` 与 PAO `eps`/`sigma` 为每个 `(分量, 实/虚部)` 组合使用
独立面板和独立纵轴，不再把所有方向或实虚部叠在同一坐标轴上；`--component all --part both`
共 12 个分组面板，`--component xx` 只画所选分量，`--part real`/`imag` 只画对应部分，
`--diagonal-only` 只保留对角分量。`optics plot` 与 PAO `eps`/`sigma` 均支持
`--yscale linear|log|symlog`（默认 `linear`）和 `--linthresh`（`symlog` 默认 `0.1`）。
`log` 只在所选面板数据全部大于 0 时允许；ε₁/σ₁ 会过零或变负、或需要跨数量级观察时用
`symlog`，其线性区半宽由 `--linthresh` 控制（默认 `0.1`）。`log`/`symlog` 的纵轴主刻度
以 `10^x` 形式显示（`symlog` 另有 `0` 和负数 `-10^x`），并带小刻度；默认刻度不足或数据
落在 symlog 线性区时会自动补足可见的主/次刻度，主刻度仍为 `10^x`；纵轴标签不追加比例名。
菜单的 PAO result plot 对 `eps`/`sigma` 显示 `Y scale`，选择 `symlog` 后显示
`Symlog linthresh`。

`--kind` 可以重复选择多个结果；多 kind 时 `-o` 是输出目录（省略时写当前目录），每个
kind 一个文件，图片按 kind 使用默认名。单 kind 仍按上面的 stdout/默认文件规则；`--file`
只搭配一个 kind。PAO/EPC 在未给 `--kind` 且存在有效输入时从输入配置推导可用结果；
bands/DOS/optics 省略 kind 的既有默认行为不变。

数据和绘图的输入默认按输入配置的 outdir/prefix 定位；报告缺失或未声明该产物时按
`<prefix>.bands.dat`、`<prefix>.eigen.dat`、`<prefix>.dos.dat`、`<prefix>.pdos.dat`
查找。只给 `--outdir` 且没有配置/命令行 prefix 时，若存在多个不同 prefix 会报错并要求
用 `--prefix` 指定；`--file FILE` 是最后的显式兜底。

结果菜单读取输入配置后只列出输入启用的受支持 kind，并用编号多选：可输入 `1,2`、`1-3`
（空格或逗号都可），也可输入 kind 名或唯一前缀；有效输入默认全选可用 kind。输入有效但
没有可用结果时会阻止提交；输入缺失保持手工填写，存在但无效时显示错误。生成表单读取源
输入后会回填可编辑的 PAO/光学/NBND 等设置，并在 `Current settings` 中显示计算状态
摘要；未显示的源设置仍由生成器保留。

能带图和 DOS 图的 `--energy-window MIN MAX` 可选，默认不设置；`bands plot` 默认用 eV，
`dos plot` 默认 `--energy-unit ev`（兼容 `ha`），在有 Fermi 能时按 `E - E_F` 显示与解释。

`--wide` 把能带或 DOS 输出为一行一个 k 点/能量点的宽表，列出 `kline,band1,...` 或
`energy_ev,dos`，方便直接导入 Origin 画图。可加 `--relative-to-fermi` 使用标量 Fermi
平移；宽表 CSV/TSV 不带 `#` 注释头，`--format dat` 使用空格分隔并保留 `#` 元数据注释。

### 交互菜单

在交互终端运行 `arestools`，会看到编号菜单：

Bands/DOS 的提取和绘图表单提供 `Run dir`、Config、Prefix、Outdir、File；提取表单还可
选择 `dat` 格式、宽表和相对 Fermi。输出留空时，`.dat` 使用默认文件命名。设置 Config 或
`Run dir` 后会自动识别唯一 prefix；只有目录匹配到多个 prefix 且尚未指定时，Prefix 字段
会以错误色提示重新指定。

在 ARES/PAO 结果表单中选定输入配置后，`Run dir`（`--dir`）保持不变，`Outdir` 以中性色
展示输入配置解析出的 `CTRL.OUTDIR`，不会额外传入 `--outdir`；若手动设置 `Outdir override`
则变绿并作为 `--outdir` 传入。EPC 输入文件只用于推导可用 kind，EPC 结果目录仍在
`Run dir` 中指定。

NSCF 菜单选定 Source SCF 后，会把源配置中菜单可改的 K-points 和 NBND 填入表单；
自动读到的值保持默认色，只有手动设置后才变绿。其他不能从菜单修改的源态参数不在摘要
显示，但生成输入时会保留并写成大写。

`bands` 的 K 点需要用户确认。选定 Source SCF 后，K-points 字段和摘要先显示 warning
黄色；即使源里有 line 路径，也要手动设置后才变成绿色。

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

结构编辑、运行检查、能带/DOS 提取和绘图、配置检查/合并也使用同样的编号表单。
`8. PAO results extraction / plotting` 在 DOS 处理下面；PAO 输入生成在
`2. NSCF / PAO input generation` 菜单里，直接选择 projection、U/V 或 properties。`9. Optics` 与
Bands/DOS 并列，按输入配置的 outdir/prefix 定位结果。`3. ARES-EPC input generation` 从
ARES TOML 源生成 ARES-EPC 控制输入；`10. ARES-EPC results` 目前提供 ARES-EPC 文本/YAML
结果的提取与绘图表单。

`Optics` 和 PAO 结果表单提供 Run directory、Config、Prefix、Outdir 和
Result file；EPC result 表单使用 Run directory、EPC input file、Result file 和
Result kinds。bands/DOS/PAO/EPC 表单用 `Result kinds` 编号多选可用结果；Optics 只有
一个结果，不显示 kind 字段。提取表单有 Format 和 Output file，绘图表单有 Component、
Part、Output image 和 Show figure。Prefix 自动识别和多 prefix 错误色沿用能带/DOS 表单
的规则。PAO plot 的 Result kinds 包含全部注册绘图类型，并额外列出 `cond` 和 `linresp`；
这两个类型从输入配置的组件/开关推导文件集合，`--file` 仍是单表覆盖入口。菜单 PAO plot
表单按所选 kind 只显示相关选择器：`eps`/`sigma` 为 Component/Part，`cond` 为
Component/Spin，`linresp` 为 Label，`sigma-dc`/`hall`/`nernst`/`mobility` 为
Column/Temperature/Mu；多 kind 显示并集，`--file` 模式未确定 kind 时显示全部。CLI 对应
`--column`、`--temperature`、`--mu`、`--spin`、`--label`。结果表单顶部的
`Run dir` 对应 `--dir`（运行目录，不被选择 Config 覆写）；`Outdir` 自动以中性色显示
输入配置解析出的 `CTRL.OUTDIR`，手动编辑 `Outdir override` 后才变绿并作为 `--outdir`
传入，输入解析摘要显示在 `Input` 行。`7. DOS/PDOS extraction / plotting` 提供
`Extract DOS/PDOS` 和 `Plot DOS/PDOS` 两个表单，在表单内选择 total/pdos。

`3. ARES-EPC input generation` 表单在 `phonon`/`elph` 下要求 Source ARES TOML (structFile)、网格或
SuperMatrix；`superconductor` 不需要源。表单还提供 Calculation、Method、Run stage、Extra
settings、Output config 和 Overwrite。提交前显示等价命令并确认；失败时保留当前设置。

生成表单读取源输入后会回填可编辑设置：NSCF 读取 kpoints/NBND 及源 `[pao]`/`[optics]`
设置；PAO projection/U-V 读取源 PAO 设置和 NBND；PAO properties 显示源计算状态和 PAO
模型设置；EPC input 显示源 ARES 输入状态。未手动修改的字段才会回填，未显示的源设置
仍由生成器保留。

先输入编号选择功能。表单里的字段也有编号；输入编号即可设置或修改。编号菜单里用 `0`
返回上一层、`q` 退出，顶层菜单用 `0` 退出。

在任何输入提示处都可以用 `:b` 返回上一级、`:q` 退出菜单；菜单顶部会一直显示
`Shortcuts: :b back, :q quit`。例如在 `Source SCF input (required):` 处输入 `:b` 会
放弃这一次输入并回到表单，其他已经设置好的值保持不变；在 `Run this command?` 确认处
输入 `:b` 等同取消本次生成。完整写法 `:back` 和 `:quit` 也可以使用。

每个表单顶部显示 `Current settings`，已经设置的值会留在那里，默认值带 `(default)`。没填的
必填项显示红色，填好后变绿；需要留意的值用 warning 黄色。选项可以输入数字，也可以输入
唯一前缀（如 `a` 表示 `automatic`）。填错或漏填时，菜单会指出要改哪一项；改完再提交即可。

每个动作都会先显示对应的 `arestools` 命令；生成输入的命令还会显示 `Current settings`
摘要、warning 和其他预检提示，确认后才写文件。
有 warning 时默认不继续，输入 `y` 才会继续；没有 warning 时直接回车即可。命令成功后退出
菜单；如果失败，会留在当前表单，已经填好的内容不会丢，修改后可以重新提交。

#### 生成 SCF 输入

1. 选 `1. SCF/relax input generation`。
2. 按编号设置 `Task`（`scf`、`relax`、`vc-relax` 或 `md`）、`Structure / output directory`、
   `K-points`。
3. 需要时修改 `Advanced settings`、`Output path` 和 `Overwrite output`。
4. 选 `Generate input file and exit`，检查命令后确认。
5. 生成的输入写到 `Output path`，默认是 `<task>.toml`（SCF 即 `scf.toml`）。

#### 生成 NSCF/bands/DOS/PDOS/optics 输入

1. 选 `2. NSCF / PAO input generation`。
2. 在 `Calculation` 里选任务，设置 `Source SCF input`。
3. 选定 Source SCF 后，`K-points` 和 `NBND` 会从源配置读进表单；这些值保持默认色，只有
   手动改过才变绿。
4. `bands` 需要把 `K-points` 设为 `line` 或 `explicit`；选定 SCF 后它先显示 warning 黄色，
   设成这两种模式后才变绿。其他任务默认复用 SCF 网格，也可以直接修改。
5. 需要时修改 `NBND`；选 `nscf` 时可以打开 PAO 附加，选 optics 时设置光学参数。
6. 选 `Create input` 并确认；输出文件默认是 `<task>.toml`。

#### 生成 PAO 输入

PAO 输入在 `2. NSCF / PAO input generation` 里直接选择三项输入生成，按投影、U/V 迭代、
性质计算三步生成：

1. 选 `2. NSCF / PAO input generation`。
2. 选 `2. Generate PAO projection input`：填 `Source SCF input` 和投影设置，生成 projection 输入。
3. 需要 U/V 迭代时用 `Generate PAO U/V solve input`；不需要就跳到下一步。
4. `Generate PAO properties input`：把第 2 步生成的投影文件填到
   `Source PAO projection input`，选择性质任务和 `Function parameters`，生成 `ares-pao` 输入。
   没设置的参数会按 ARES 默认值写入。

### Python 脚本

用 `AresInput` 可以从模板或已有文件生成、修改 ARES 输入：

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

模板里没有的块会在设置参数时自动创建，写出时统一使用 ARES 大写名称、数字枚举和布尔值。
读取已有输入、固定势模板、PAO 性质模板、参数路径、数组和检查方式见
[Python API](PYTHON_API.md)。

ARES-EPC 控制输入也有对应的 `EpcInput`；接口、默认值和注释开关见
[Python API](PYTHON_API.md)。

结果后处理同样可以从 Python 调用：`resolve_data_source()` 按输入配置/outdir/prefix 定位
输出，`read_*`/`*_to_dataset` 读取和转换数据，`render_dataset()` 导出，`plot_*` 绘图；
完整 CLI 与导入接口对应关系见 [README](../../README.md) 和 [Python API](PYTHON_API.md)。

需要绑定一次运行位置时，用 `AresRun`/`ResultReader`：

```python
from ares_tools import AresRun

run = AresRun("RUN", prefix="si")
context = run.inspect()
bands = run.results.bands()
dos = run.results.dos()
```

`ResultReader("RUN", config=..., prefix=..., outdir=...)` 也可单独使用，按 kind 读取
`bands`/`dos`/`pdos`/`optics`/PAO/EPC 结果；每个方法支持 `file=` 兜底。

### PAO 投影、U/V 求解与性质计算

三个子命令是 `projection`、`uv`、`properties`，参数都用命令行选项给出：

```bash
# 1. PAO 投影：SCF 输入生成投影/模型输入
arestools pao projection --from scf.toml --pao-basis upf --pao-interp \
  -o pao_projection.toml

# 2. PAO U/V 迭代求解：SCF 输入生成 U/V 求解输入
arestools pao uv --from scf.toml --pao-basis upf --pao-interp \
  --pao-acbn0 --pao-eacbn0 --pao-eacbn0-v-cutoff 2.6 -o pao_uv.toml

# 3. PAO 性质计算：读取第 1 步的投影输入，生成 ares-pao 性质输入
arestools pao properties --from pao_projection.toml \
  --pao-hk --pao-dos --pao-dos-grid 4 4 4 \
  --pao-dos-energy -10 2 121 -o pao_properties.toml
```

`properties` 读取可组装模型的已有输入（PAO 投影输入，或带 `[PAO]` 组装表的电子输入），
沿用这份模型，只生成独立 `ares-pao` 的性质输入；投影之后的性质计算由 `ares-pao` 完成，
运行方式是 `ares-pao pao_properties.toml`。ARES2026 不再使用 `pao_mode`：PAO 阶段由运行
入口决定，`[PAO]` 出现即表示组装，所有 PAO 产物写到 `outdir`；旧输入的 `pao_mode`/
`pao_output` 会被 ARES 拒绝。

`ares-pao` 只需要 `[control]` 的 `prefix`/`outdir` 和 `[pao]`，其余上下文从
`<outdir>/<prefix>.input.toml` 快照继承；`properties` 默认写
`calculation = "pao"`，因此只生成 `[control]`（calculation/prefix/outdir）和 `[pao]`
（需要 k 点时再加 line `[kpoints]`），不复制 `structure`、`[[SPEC]]`、`[system]`、
`[output]` 等块。来源的 `prefix` 保持不变；来源 `outdir` 按来源文件目录解析后，会改写为
相对输出文件目录的同一实际路径，缺省使用 ARES 默认 `ares`/`./`。`--pao-bands` 的 k 点
优先级为显式 `--kpoints`、来源输入、最小 PAO 来源的快照；都没有 line 路径则报错。
生成器不会用输出覆盖来源输入或该快照。

为 `pao_bands` 直接提供 k 点：

```bash
arestools pao properties --from pao_projection.toml \
  --pao-bands \
  --kpoints line --path 'G:0,0,0;X:0.5,0,0' --npoints 20 \
  -o pao_properties.toml
```

`--kpoints` 也接受只含 `[kpoints]` 的片段文件；模式只支持 `line`。菜单选中 `pao_bands`
后会多出 `Band k-points` 字段，来源/快照已有 line 路径时可留空。

`projection`/`uv` 会补缺失的常用 ARES PAO 默认参数（基组、阈值、shift、spinor），`uv`
在启用 ACBN0/eACBN0 时补迭代上限、容差和 mixing 等默认值；`nscf --attach-pao` 只附加
`[PAO]` 表（不补投影默认值）。

- `projection` 不允许 U/V、性质任务，以及由独立 `ares-pao` 处理的后续设置（files 阶段、
  `pao_sparse`、模型变换、`pao_adaptive`、`pao_position_dipoles`）。
- `uv` 要求 `--pao-acbn0` 或 `--pao-eacbn0`，也不允许性质任务和上述后续设置。
- `properties` 的 `files` 输入至少需要性质任务、`pao_hrs_full_fft`、非默认模型变换或
  `pao_sparse` 中的一项；它根据投影输入生成独立 `ares-pao` 性质输入，只保留性质计算需要的
  设置。当前 CLI/菜单主要提供性质任务和常用参数，`pao_sparse`、`pao_hrs_full_fft` 和模型
  变换可通过 Python API 或直接编辑 TOML 设置。常见任务包括 `--pao-hk`、`--pao-z2pack`、
  `--pao-bands`、`--pao-dos`、`--pao-optics`、`--pao-transport`、`--pao-topology`、
  `--pao-band-occ`、
  `--pao-effective-mass`、`--pao-density`、`--pao-ipr`、`--pao-kappa`、`--pao-hall`、
  `--pao-mobility`、`--pao-emissivity`、`--pao-conductivity`。
- 常用参数也直接支持，例如 `--pao-dos-grid`、`--pao-dos-energy`、`--pao-dos-delta`、
  `--pao-optics-grid`、`--pao-optics-energy`、`--pao-temperature-k`、`--pao-tau-fs`、
  `--pao-topology-mode`、`--pao-topology-grid`、`--pao-adaptive`、`--pao-fermi-surface`、
  `--pao-doping` 等。
- `properties` 菜单的 `Function parameters` 子菜单按 DOS、光学、输运、拓扑、电导、
  Fermi surface/doping 和任务文件分组设置直接参数；选中功能里没设置的参数会按 ARES
  默认值补入，显式参数优先。
- `--pao-bands` 需要 line `[kpoints]`；可用 `--kpoints line ...` 或片段文件提供，菜单有
  `Band k-points` 字段；未提供时回退到来源/快照，仍缺少则报错。
- NSCF 附加 PAO 使用 `arestools nscf --attach-pao` 和直接 PAO 参数；`config derive` 已移除。

### 结构编辑

```bash
arestools structure supercell ares.cell -o super.cell --repeat 2 2 1
arestools structure fix ares.cell -o fixed.cell --atoms 1-3,5 --axes xz
arestools structure vacuum ares.cell -o slab.cell --thickness 15 --axis c
arestools structure align-z ares.cell -o centered.cell
```

- `supercell`：整数倍超胞，保留物种顺序和逐轴运动标志。
- `fix`：1-based 全局原子编号/范围，`--axes` 支持 `x`/`y`/`z` 任意组合；默认 `xyz`。
- `vacuum`：沿指定晶格矢量每侧增加指定 Å 厚度并居中；`--thickness` 是每侧厚度，`--axis`
  可选 `a`/`b`/`c`，默认 `c`。菜单表单默认输出分别为 `supercell.cell`、`fix.cell`、
  `vacuum.cell`、`center.cell`。
- `align-z`：二维材料沿 c 轴居中，不旋转晶格、不改变晶胞。
- 输出默认拒绝覆盖；`--force` 替换输出文件，输出不能是输入结构本身。

### 生成配置

从 `ares.cell` 生成 SCF 配置（k 点必须显式指定，可直接写模式或传片段文件）：

```bash
arestools config init --task scf --kpoints gamma -o scf.toml
arestools config init --task scf \
  --kpoints automatic --grid 4 4 4 \
  -o scf.toml
```

省略 `--structure` 时默认读取当前目录的 `ares.cell`；显式给出 `--outdir` 时从该目录的
`<prefix>.final.cell` 或 `final.cell` 取最终结构，多个候选时需 `--prefix` 或 `--structure` 消歧。
`config init` 不提供默认 k 点；`--kpoints` 可接受 `gamma`/`automatic`/`spacing`/`reduced`/
`explicit`/`line` 模式，也可接受一个 `[KPTS]` 片段文件（片段只是补充入口）。直接模式使用与
`kpoints generate` 相同的采样参数（如 `--grid`、`--path`、`--points`、`--auto-path` 等）。
常见任务支持 `scf`、`relax`、`vc-relax`、`md`；默认从结构的物种标签生成
`<元素>.upf` 映射，`PPDIR` 默认 `.`；需要其他赝势时用 `--species`/`--pseudo-dir` 覆盖，
工具不会检查赝势文件是否存在，也不会猜其他文件名。固定势任务（`nscf`/`bands`/`dos`/
`pdos`/`optics`）通过 `nscf` 命令从 SCF 配置生成：

```bash
arestools nscf --from scf.toml --task bands \
  --kpoints line --path "G:0,0,0;X:0.5,0,0" --npoints 20 -o bands.toml

arestools nscf --from scf.toml --task dos -o dos.toml
```

光学输入可以用片段，也可以直接给 Hartree 参数（两种方式不能同时用）：

```bash
arestools nscf --from scf.toml --task optics \
  --optics-omega-max 1.102479665270 \
  --optics-npoints 600 \
  --optics-broadening 0.004997907816 \
  -o optics.toml
```

`nscf` 接受全部 k 点模式；`bands` 需要 line 或 explicit k 点。可以直接用 `--kpoints MODE`
加对应参数生成，也可以用 `--kpoints KPTS.toml` 片段（片段是补充入口）。`dos`/`pdos`/
`optics` 默认复用源 SCF 网格，也可用直接 k 点或片段覆盖。`--dry-run` 只预检并打印 warning，
不写目标文件。`--attach-pao` 与直接 PAO 选项仅用于 `--task nscf`。
`config derive` 已移除。

生成的模板会带上基础 `[SYS]`（`ECUT`/`ERHO`/`NBND`/`OCC`/`SMEAR`/`DEGAUSS`）、`[SYMMET]`
（默认 true，hybrid false）、`[ELEC]` 和任务需要的 `[OUT]`/`[ION]`/`[LATT]` 设置；
SCF/relax/vc-relax 写 `FORCES`/`STRESS = true`。固定势派生输入按任务写 `[OUT]` 基础，
补齐 `[SYS]`/`[ELEC]`/`[SYMMET]` 缺失字段，移除源 `FORCES`/`STRESS`；`optics` 补 `[OPT]`
默认。`pao properties` 仍只写 `[control]`/`[pao]`/必要 `[KPTS]`，不写 `[SYS]`。打开自旋、
vdW、DFT+U/V 等选项时，对应设置也会一起写入。`vc-relax` 可用
`--cell-dofree all|x|y|z|xy|xz|yz|xyz|shape|volume|2dxy` 设置晶格自由度。

### 检查与合并配置

```bash
arestools config check scf.toml
arestools config apply --target ares.toml --fragment update.toml --dry-run
arestools config apply --target ares.toml --fragment update.toml --replace
```

`config apply` 只合并简单顶层 section；默认追加，替换已有 section 需要 `--replace`；有变化时
先生成 `<target>.bak`，已有备份则递增编号，不覆盖旧备份。

### 生成 k 点

```bash
arestools kpoints generate --mode automatic --grid 4 4 4 \
  -o kpoints.toml

arestools kpoints generate --mode reduced \
  --generators "0,0.125,0.125;0.125,0,0.125;0.125,0.125,0" \
  -o reduced.toml

arestools kpoints generate --mode line --npoints 20 \
  --auto-path --structure structure.cell --pbc 1 1 0 \
  -o kpoints.toml
```

模式：

- `gamma`：Gamma-only；
- `automatic`：规则网格 `KGRID`/`KSHIFT`；
- `spacing`：按倒空间间距 `KSPACING`；
- `reduced`：ARES 生成格点 `KGEN`/`KSHIFT`，由 ARES 运行时按对称性约化；
- `explicit`：显式权重点文件；
- `line`：手动 `--path`/`--path-file`，或用 `--auto-path` 自动生成。

手动路径示例：

```bash
arestools kpoints generate --mode line --npoints 20 \
  --path 'G:0,0,0;X:0.5,0,0;M:0.5,0.5,0' \
  -o kpoints.toml
```

自动路径会根据 `ares.cell` 和 `--pbc` 生成默认高对称路径，只采用第一段。PBC 是
periodic boundary conditions，
三个数分别对应晶格矢量 a/b/c：`1` 表示该方向周期重复，`0` 表示该方向隔离；至少一个方向必须为
`1`，默认 `1 1 1`。例如：

- 3D 晶体：`--pbc 1 1 1`
- 2D 片层（c 轴为真空）：`--pbc 1 1 0`
- 1D 链：`--pbc 1 0 0`

菜单路径是 `SCF/relax input generation` → `K-points` → mode `line`：先问 Path source
（`1=auto`、`2=text`、`3=file`），再按来源填写路径/PBC，最后问每段点数。选 `auto` 后
询问 PBC 并显示 `a, b periodic; c isolated` 这样的摘要。自动路径有多段时只采用第一段并打印
warning；其他段用 `--path` 手动提供，工具不会拼接断点。

## 输入/输出约定

- ARES TOML 接受大写名称和规范小写名称，枚举可写 ARES 枚举词或数字；生成片段统一用大写
  名称和数字枚举。
- 生成的 ARES/PAO/EPC 输入带字段注释，枚举字段的注释说明数值码含义。
- 结果文件缺少必需字段/列、出现坏行或格式不支持时明确失败。
- 数据输出写 stdout 或文件；诊断和 warning 写 stderr。
- 非 TTY 环境不等待输入；交互菜单只在 TTY 中使用。
- 改写配置前会先备份；没有全局用户配置文件，也不读取 `HOME` 下的配置。

## 当前范围限制

- 原生 ARES 光学、`ares-pao` 文本结果和 ARES-EPC 文本/YAML 结果的后处理已经支持；
  PAO 文本结果支持 `pao extract/plot`，EPC 文本/YAML 结果支持 `epc extract/plot`（HDF5
  不在范围内）。PAO 投影、U/V 求解、性质计算和独立 `ares-pao` 输入生成已经支持；
  Wannier 输入生成不在范围内。
- ARES-EPC 控制输入支持 `dftCode=ares` 的 `phonon`/`elph`/`superconductor`，也支持读取已有
  EPC 输入后修改；本工具不运行 ARES-EPC。
- ARES 本身由外部程序运行；作业提交、`.log` 科学数据解析和 PAW/WFC/PAW 重构都不在这个
  包内。
- 当前发布版本是 `0.5.2`。
- 支持 Python 3.10 及以上，CI 在 Ubuntu 上验证 3.10–3.15。

更多兼容与变更规则见 [发布与兼容说明](RELEASE_AND_COMPATIBILITY.md)。
