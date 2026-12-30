# T38-EPC_INPUT 设计

- 状态：已完成（R1 CLI/输入模型、R2 一级菜单）
- 任务：`T38-EPC_INPUT`
- 依据：ARES-EPC `10eba0bd`（v1.0.0）的 `src/inputKeys.h`、
  `docs/en/user/03_reference/input_and_interfaces.md`、`keys_*.md` 和
  `utils/submit.py` 的输入键清单；ARES 输入生成 T09/T25/T26
- ARES-EPC 基线：`7907333` 起的 T38 输入模型，已在 T44-EPC_V1_SYNC 同步到
  `10eba0bd`（v1.0.0）的 88 键
- 相关设计：[总体设计](ARES_TOOLS_DESIGN.md)第 5.9 节，
  [T37-EXTENDED_POSTPROCESS](T37_EXTENDED_POSTPROCESS.md)（EPC 结果后处理）
- 范围：生成 ARES-EPC 控制输入，覆盖 `dftCode=ares` 下的 `phonon`、`elph` 和
  `superconductor`
- 非目标：运行 ARES-EPC；支持 VASP/QE/ACNN 的 `dftCode`；完整复制 ARES-EPC 的逐键
  默认值和科学校验；修改 T37 的结果后处理
- 非目标（软件边界）：从 EPC 输入生成 `SUPERCELL.*/DISP.*/ares.toml` 等 ARES
  超胞/位移输入属于 ARES-EPC preprocess，由 ARES-EPC 自己完成；本包只生成 EPC 控制
  输入文件。

## 1. 位置和原则

ARES-EPC 使用独立的 `key = value` 控制文件，与 ARES TOML 分开。输入生成的入口和
`config init`、`nscf`、`pao` 一样放在 `ares` 输入域，CLI 只做参数解析，菜单只做
状态化表单。

- ARES 本体生成逻辑的对应关系：先确定源 ARES 输入和目标，再按任务约束生成文件；
  `--force` 保护已有文件；生成逻辑放在 `ares` 输入域，不写在 CLI 或菜单中。
- `phonon`/`elph` 必须从 ARES TOML 源读取 `structFile`，并写 `dftCode = "ares"`。
  源文件用现有 `load_config` 校验。
- `superconductor` 不读取结构源，不写 `structFile`、`dftCode`、`calcRun`、`qMesh`、
  `kMesh` 或 `superMatrix`。
- 写入用户显式设置的键、流程必需键、按 `calcType` 选择的常用默认配置，以及启用功能/方法
  时的基础默认参数；其余键交给 ARES-EPC 默认值。用户显式值优先，不伪造 ARES 的
  `automatic` 值。

## 2. 输入模型

`src/ares_tools/ares/epc.py` 提供 `EpcInput`（有序键值映射）和 `build_epc_input`。

- 键清单来自 ARES-EPC `10eba0bd`（v1.0.0）的 88 个注册键；未知键在生成前报错。
  `EpcInput.load` 也按同一键表校验，旧输入里的改名/删除键给出明确未知键错误，不做自动
  迁移（见 [T44-EPC_V1_SYNC](T44_EPC_V1_SYNC.md)）。
- CLI 强控制的键（`calcType`、`calcMethod`、`calcRun`、`structFile`、`dftCode`、
  `qMesh`、`kMesh`、`superMatrix`）不允许再用 `--set` 覆盖；分别由专用选项控制。
- 其余键都可以通过可重复的 `--set KEY=VALUE` 传入，值按原样写出。这样 88 个键没有
  在 Python 中复制完整类型表，但 ARES-EPC 的程序仍会拒绝错误值。
- `EpcInput.render()` 默认输出稳定的 `key = value` 文本并带字段注释；`comments=False` 时不写
  文件头和字段注释。字符串写成双引号，整数向量和
  3x3 矩阵写成方括号形式；字段注释写在参数值后并按 EPC 第 40 列规则对齐 `#`（ARES-EPC 解析器也接受整行 `#`/`!`
  注释），
  注释来自 ARES-EPC `inputKeys.h` 的字段说明，字符串枚举同时写出允许值。
- Python API 与 `AresInput` 对齐：`EpcInput.load()` 读取已有输入；`from_ares()`/
  `from_superconductor()` 构造模板；`set()` 接受 Python 类型；`write()` 原子写出；
  `copy()` 返回独立副本；`write()`/`render()` 默认带注释，并支持 `comments=False`。`load()`
  按 ARES-EPC 原生行语法读取：`key = value`、可省略
  引号/方括号的标量和数组、以 `#`/`!`/`/` 开头的注释行，以及不带 `=` 的续行。
- 常用默认配置由 `EPC_PROFILE_DEFAULTS` 提供；功能默认值由 `EPC_FEATURE_DEFAULTS`/
  `EPC_METHOD_DEFAULTS` 和 `apply_epc_defaults()` 承担。`build_epc_input()` 先补常用默认
  配置，再补功能/方法默认值；`EpcInput.set()` 和 `EpcInput.load()` 也会补齐功能/方法缺失项。
- `structFile` 写成源 ARES TOML 相对输出文件所在目录的路径；ARES-EPC 按进程工作目录解析
  `structFile`，因此通常在输出目录启动 ARES-EPC 或保持该相对路径有效。`dftCode` 写入 `ares`。

## 3. 生成规则

默认值：

| `calcType` | `calcMethod` 默认 | `calcRun` 默认 | 默认输出 | 源要求 |
| --- | --- | --- | --- | --- |
| `phonon` | `nondiagonal` | `preprocess` | `phonon.in` | `--from` 必填 |
| `elph` | `nondiagonal` | `preprocess` | `elph.in` | `--from` 必填 |
| `superconductor` | `MAD` | 不写 | `superconduct.in` | 不使用 `--from` |

约束：

- `phonon`/`elph` 的 `calcMethod` 只能是 `nondiagonal` 或 `diagonal`；
  `superconductor` 只能是 `MAD`、`McMillan` 或 `Eliashberg`。
- `nondiagonal` 要求 `--qmesh NX NY NZ`，并拒绝 `--supermatrix`；
  `diagonal` 要求 `--supermatrix` 的 9 个整数且行列式为正，并拒绝 `--qmesh`。
- `kMesh` 只用于 `elph`；`qMesh`/`kMesh` 的分量必须为正。
- `superconductor` 拒绝 `--from`、`--calc-run`、`--qmesh`、`--kmesh` 和
  `--supermatrix`。
- `structFile` 源文件必须存在并通过 ARES TOML 读取；不复制源中的结构、赝势或电子态
  参数，ARES-EPC 通过 `structFile` 读取它们。
- 覆盖已有输出默认拒绝，`--force` 才替换；写入使用 `core.fs.write_text` 的原子写。
- `--dry-run` 只做源/参数/覆盖检查，不写文件；菜单用同一预检路径显示 warning/error。

`calcType` 的默认是 `phonon`，与 ARES-EPC 自身默认一致；`elph` 和
`superconductor` 可显式选择。

常用默认配置（`EPC_PROFILE_DEFAULTS`；只在字段缺失时写入，显式值优先）：

- `phonon`：`dispAmplitude = 0.01`、`useCentralDiff`、`forceExplicitMinusDisplacement`、
  `useSymmetry`、`useTimeReversalSymmetry`、`symTolerance`、`acousticSumRule`、
  `scfKPointsMode`、`minPhononFreq`、`saveForceConstants`、`savePhononFreq`；默认打开
  `calcPhononThermal`、`calcPhononDos`、`calcPhononSpectrum`。
- `phonon` 的 `diagonal` 方法不自动打开热力学/DOS，因为 `qMeshFine` 必须显式给出；保留
  `calcPhononSpectrum`。
- `elph`：`dispAmplitude = 0.001`、上述位移/对称性设置、`elphBandRange = "all"`、
  `elphWfcSource = "nscf"`、`elphWfcKPoints = "full"`、`checkProjectability = true`、
  `saveElphMatrix = true`；
  默认打开 `calcElphLambda`、`calcElphAlpha2F`、`calcElphPhononSelfEnergy`。显式设置
  `elphWfcSource = "scf"` 时不再写 `scfKPointsMode`。
- `superconductor`：`scMuStar = 0.10`、`scAlpha2FFile = "elph_alpha2f.dat"`、
  `scLambdaTotalFile = "elph_total_lambda.yaml"`。

功能默认值（来源：ARES-EPC `10eba0bd` 的 `input_keys.md`/`keys_*.md` 默认值）：

- `calcPhononThermal`：`phononTemperatureRangeK = [0, 1000, 10]`、`minPhononFreq = 1e-5`；存在
  `qMesh` 时补 `qMeshFine = qMesh`。
- `calcPhononDos`：`phononDosRangeTHz = auto`、`minPhononFreq = 1e-5`；存在 `qMesh` 时补
  `qMeshFine`。
- `calcPhononSpectrum`：无非自动数值默认值，不自动写路径。
- `calcElphLambda`/`calcElphPhononSelfEnergy`：`phononSelfEnergyMethod = "double-delta"`、
  `phononSelfEnergyDoubleDeltaSmearingEV = [0.05, 0.5, 0.05]`、`minPhononFreq = 1e-5`。
- `calcElphAlpha2F`：上述电声基础参数，另加 `alpha2FRangeTHz = auto`。
- `calcElphElectronSelfEnergy`：`electronSelfEnergyEtaEV = 0.05`、
  `elphTemperatureRangeK = [50, 300, 50]`、`minPhononFreq = 1e-5`。
- `calcMethod = Eliashberg`：补 `scEliashbergPhononCutoffFactor = 40`、
  `scEliashbergMaxMatsubaraPoints = 40000`、`scEliashbergMaxIterations = 500`、
  `scEliashbergTcSearch = true`、`scEliashbergMixing = 0.7`、
  `scEliashbergTolerance = 1e-10`、`scEliashbergTcToleranceK = 0.1`。ARES-EPC 的
  `scEliashbergSourceBroadeningEV` 默认由输入谱自动选单一展宽块，生成器不再写入过时的
  `0.05`；需要时由用户显式设置。

`phononDosSmearingWidthTHz`、`alpha2FSmearingWidthTHz`、高对称路径、
`scEliashbergTemperatureRangeK` 等 `automatic` 值不自动写入。

## 4. CLI

```text
arestools epc input [--from SCF.toml]
                    [--calc-type phonon|elph|superconductor]
                    [--calc-method nondiagonal|diagonal|MAD|McMillan|Eliashberg]
                    [--calc-run preprocess|postprocess]
                    [--qmesh NX NY NZ] [--kmesh NX NY NZ]
                    [--supermatrix M11 M12 M13 M21 M22 M23 M31 M32 M33]
                    [--set KEY=VALUE]...
                    [-o FILE] [--force] [--dry-run]
```

示例：

```bash
arestools epc input --from scf.toml --calc-type elph \
  --qmesh 2 2 2 --kmesh 4 4 4 -o elph.in

arestools epc input --calc-type superconductor \
  --set scAlpha2FFile=elph_alpha2f.dat \
  --set scLambdaTotalFile=elph_total_lambda.yaml -o superconduct.in
```

`default_epc_output` 按 `calcType` 返回上表的默认文件名。`epc` 命令同时保留 T37 的
`extract`/`plot` 子命令；新增的 `input` 子命令不改变结果命令。

## 5. 一级菜单

顶层新增 `ARES-EPC input generation`，放在输入生成组，紧跟 `NSCF / PAO input generation`。它是独立的
一级操作，不放在 `ARES-EPC results` 下。`ARES-EPC results` 继续只包含 ARES-EPC 结果提取和
绘图。

菜单表单字段按状态显示：

- Source ARES TOML (structFile)（`phonon`/`elph` 必填）；
- Calculation、Method；
- Run stage（`phonon`/`elph`）；
- qMesh（非对角）或 SuperMatrix（对角）、kMesh（`elph`）；
- Extra settings（用分号分隔的 `key=value`）；
- Output config、Overwrite output。

表单保留 `Current settings`，失败时留在当前表单并保留设置，成功后退出。字段颜色和
必填提示沿用 T20；提交时该表单会展示等价 `arestools epc input ...` 命令并在执行前
确认，执行前先以 `--dry-run` 预检。

## 6. 测试和边界

- 输入模型测试覆盖 ARES 源校验、`structFile` 相对输出目录、默认文件名/方法、对角/非对角
  约束、超导无源分支、`--set` 键名校验和覆盖保护。
- CLI 测试使用 `tests/fixtures/ares_runs/scf_si_gamma/ares.toml` 作为真实 ARES TOML
  源；没有伪造 ARES-EPC 运行结果。
- 菜单测试覆盖顶层编号、状态化表单、输入参数和 `--set` 透传。
- 不执行 ARES-EPC，不读取 WFC/PAO 模型/HDF5。

后续可以扩展：VASP/QE/ACNN 源、已有 ARES-EPC 输入的读取和合并、逐键默认值/类型表、
更多直填选项。当前不把这些未验证的行为当作已有能力。
